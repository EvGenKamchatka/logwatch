"""Главный цикл logwatch: опрос роутеров, классификация, отправка алертов."""
import argparse
import time
from concurrent.futures import ThreadPoolExecutor

from .collect import Runner, collect_log
from .config import build_ros_profiles, load_routers, load_secrets
from .cursor import new_events
from .logparse import parse_line
from .notify import fetch_new_chat_ids, send_all
from .rules import classify, seen_key, squash
from .state import State
from .summarize import maybe_llm, render

DOWN_TEXT = "{name}: нет связи более 5 минут (свет/оплата/железо?)"
UP_TEXT = "{name}: снова на связи, лежал {sec} с"
AUTH_TEXT = "{name}: проблема учётки/службы ssh (auth_error)"
CHANNEL_TOKENS = {"telegram": "TELEGRAM_TOKEN", "max": "MAX_TOKEN"}


class RealDeps:
    collect_log = staticmethod(collect_log)
    send_all = staticmethod(send_all)
    fetch_new_chat_ids = staticmethod(fetch_new_chat_ids)
    maybe_llm = staticmethod(maybe_llm)
    now = staticmethod(time.time)


def _emit(text, kind, profile, state, secrets, deps, sent):
    chats = state.get_chat_ids()
    result = deps.send_all(text, secrets, chats)
    ok = any(result.values())
    state.record_alert(kind, profile, text, ok)
    sent.append(text)
    return ok


def _refresh_chat_ids(state, secrets, deps):
    for channel, token_key in CHANNEL_TOKENS.items():
        token = secrets.get(token_key)
        if not token:
            continue
        ids, _ = deps.fetch_new_chat_ids(channel, token, 0)
        for chat_id in ids:
            state.add_chat_id(channel, chat_id)


def run_cycle(routers, state, secrets, deps) -> list:
    """Один проход по роутерам. Возвращает отправленные тексты."""
    now = deps.now()
    runner = getattr(deps, "runner", None)
    if runner is None:
        runner = deps.runner = Runner()
    sent = []

    _refresh_chat_ids(state, secrets, deps)

    if state.get_chat_ids():
        for alert in state.pending_alerts():
            result = deps.send_all(alert["text"], secrets, state.get_chat_ids())
            sent.append(alert["text"])
            state.mark_resent(alert)
            alert["sent_ok"] = any(result.values())

    ros_ro = getattr(deps, "ros_ro", None)
    profiles_ini = getattr(deps, "profiles_ini", None)

    def _collect(router):
        try:
            return router, *deps.collect_log(router, ros_ro, profiles_ini)
        except Exception:
            return router, "unreachable", []

    with ThreadPoolExecutor(max_workers=8) as pool:
        collected = list(pool.map(_collect, routers))

    for router, status, lines in collected:
        signal = runner.note(router.profile, status, now)
        if signal == "down":
            _emit("🔴 " + DOWN_TEXT.format(name=router.name), "critical", router.profile, state, secrets, deps, sent)
        elif signal and signal.startswith("up:"):
            _emit("✅ " + UP_TEXT.format(name=router.name, sec=signal[3:]), "critical", router.profile, state, secrets, deps, sent)
        if status == "auth_error":
            key = f"auth:{router.profile}"
            if not state.was_sent(key, now):
                if _emit("🟡 " + AUTH_TEXT.format(name=router.name), "security", router.profile, state, secrets, deps, sent):
                    state.mark_sent(key, now)
            continue
        if status != "ok":
            continue

        events = [e for e in (parse_line(ln) for ln in lines) if e]
        new, cursor = new_events(state.get_cursor(router.profile), events)
        if cursor:
            state.set_cursor(router.profile, cursor)
        items = [(k, e) for e in new if (k := classify(e))]
        unseen = [(k, e) for k, e in items if not state.was_sent(seen_key(k, e), now)]
        squashed = squash(unseen)
        if not squashed:
            continue
        text = deps.maybe_llm(render(router.name, squashed), secrets.get("GIGACHAT_URL", ""))
        if _emit(text, squashed[0][0], router.profile, state, secrets, deps, sent):
            for k, e in unseen:
                state.mark_sent(seen_key(k, e), now)

    return sent


def main(argv=None):
    ap = argparse.ArgumentParser(prog="logwatch")
    ap.add_argument("--routers", required=True)
    ap.add_argument("--secrets", required=True)
    ap.add_argument("--state", default="state.json")
    ap.add_argument("--ros-ro", required=True)
    ap.add_argument("--period", type=int, default=60)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-notify", action="store_true")
    args = ap.parse_args(argv)

    routers = load_routers(args.routers)
    secrets = load_secrets(args.secrets)
    state = State(args.state)
    profiles_ini = build_ros_profiles(
        routers, args.state + ".routers.ini",
        "../../../_private/credentials/watch_log_bot.pass")

    deps = RealDeps()
    deps.runner = Runner()
    deps.ros_ro = args.ros_ro
    deps.profiles_ini = profiles_ini
    if args.dry_notify:
        def _print(text, secrets_, chats):
            print(text)
            return {"telegram": True, "max": True}
        deps.send_all = _print

    while True:
        run_cycle(routers, state, secrets, deps)
        state.save()
        if args.once:
            break
        time.sleep(args.period)


if __name__ == "__main__":
    main()
