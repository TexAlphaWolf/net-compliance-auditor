"""The netdrift command line: backup, check, drift, policy and measure."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from netdrift import __version__, engine, report, sources
from netdrift.model import SEVERITIES, Snapshot, severity_rank


def _load_target(path: str) -> list[Snapshot]:
    p = Path(path)
    if p.is_dir():
        return sources.read_dir(p)
    return [sources.load(p)]


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def _ids(value: str | None) -> set[str] | None:
    return {x.strip().upper() for x in value.split(",") if x.strip()} if value else None


def cmd_backup(args: argparse.Namespace) -> int:
    if not Path(args.source).exists():
        sys.stderr.write(f"path not found: {args.source}\n")
        return 2
    snaps = _load_target(args.source)
    if not snaps:
        sys.stderr.write(f"no config files found under {args.source}\n")
        return 2
    store = engine.Store(args.store)
    changed = store.backup(snaps, message=args.message)
    if changed:
        print(f"backed up {len(snaps)} device(s); changed: {', '.join(changed)}")
    else:
        print(f"backed up {len(snaps)} device(s); no changes since last backup")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    p = Path(args.path)
    if not p.exists():
        sys.stderr.write(f"path not found: {args.path}\n")
        return 2
    snaps = _load_target(args.path)
    findings = engine.check(snaps, only=_ids(args.only), skip=_ids(args.skip), min_severity=args.min_severity)
    _emit(report.render_findings(findings, args.format), args.out)
    if args.fail_on != "none":
        gate = severity_rank(args.fail_on)
        if any(severity_rank(f.severity) <= gate for f in findings):
            return 1
    return 0


def cmd_drift(args: argparse.Namespace) -> int:
    if args.store:
        store = engine.Store(args.store)
        if not args.device or not args.get_from:
            sys.stderr.write("drift --store needs --device and --from\n")
            return 2
        d = store.drift_since(args.device, args.get_from, args.to)
    else:
        if not args.before or not args.after:
            sys.stderr.write("drift needs two config files (before after), or --store/--device/--from\n")
            return 2
        for f in (args.before, args.after):
            if not Path(f).exists():
                sys.stderr.write(f"path not found: {f}\n")
                return 2
        d = engine.drift(sources.load(args.before), sources.load(args.after), args.before, args.after)
    _emit(report.render_drift(d, args.format), args.out)
    return 1 if (args.fail_on_drift and d.changed) else 0


def cmd_collect(args: argparse.Namespace) -> int:
    from netdrift import collect

    text = collect.fetch(
        args.host,
        args.user,
        password=args.password,
        key_filename=args.key,
        known_hosts=args.known_hosts,
        port=args.port,
        command=args.command,
    )
    snap = sources.from_text(text, device=args.device or args.host)
    if args.store:
        changed = engine.Store(args.store).backup([snap], message=args.message)
        print(f"collected {snap.device} [{snap.vendor}]; {'changed' if changed else 'no change'}")
    else:
        out = args.out or f"{snap.device}.conf"
        Path(out).write_text(text, encoding="utf-8")
        print(f"collected {snap.device} [{snap.vendor}] -> {out}")
    return 0


def cmd_policy(args: argparse.Namespace) -> int:
    _emit(report.catalogue(args.format), args.out)
    return 0


def cmd_measure(args: argparse.Namespace) -> int:
    from netdrift import measure

    data = measure.measure(Path(args.samples), Path(args.trap))
    measure.write(data, Path(args.out), make_figure=not args.no_figure)
    print(measure.headline(data))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="netdrift", description=__doc__)
    p.add_argument("--version", action="version", version=f"netdrift {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("backup", help="snapshot configs into a git-backed store")
    b.add_argument("source", help="a config file or a directory of them")
    b.add_argument("--store", required=True, help="the backup store directory")
    b.add_argument("--message", help="commit message for this backup")
    b.set_defaults(func=cmd_backup)

    c = sub.add_parser("check", help="check configs against the compliance policy")
    c.add_argument("path", help="a config file or a directory of them")
    c.add_argument("-f", "--format", choices=report.FORMATS, default="text")
    c.add_argument("-o", "--out", help="write the report to a file instead of stdout")
    c.add_argument("--only", help="comma-separated rule ids to run")
    c.add_argument("--skip", help="comma-separated rule ids to skip")
    c.add_argument("--min-severity", choices=SEVERITIES, help="ignore rules below this severity")
    c.add_argument("--fail-on", choices=(*SEVERITIES, "none"), default="high", help="exit 1 on a finding this severe")
    c.set_defaults(func=cmd_check)

    d = sub.add_parser("drift", help="diff two configs, or two store versions, ignoring volatile lines")
    d.add_argument("before", nargs="?", help="older config file")
    d.add_argument("after", nargs="?", help="newer config file")
    d.add_argument("--store", help="use a backup store instead of two files")
    d.add_argument("--device", help="device name (with --store)")
    d.add_argument("--from", dest="get_from", help="older ref, e.g. a commit (with --store)")
    d.add_argument("--to", default="HEAD", help="newer ref (with --store), default HEAD")
    d.add_argument("-f", "--format", choices=report.FORMATS, default="text")
    d.add_argument("-o", "--out", help="write the report to a file instead of stdout")
    d.add_argument("--fail-on-drift", action="store_true", help="exit 1 if anything changed")
    d.set_defaults(func=cmd_drift)

    col = sub.add_parser("collect", help="pull a running-config over SSH into a file or the store")
    col.add_argument("host", help="device hostname or IP")
    col.add_argument("--user", required=True, help="SSH username")
    col.add_argument("--password", help="SSH password")
    col.add_argument("--key", help="SSH private key file")
    col.add_argument("--known-hosts", help="known_hosts file to verify the device's host key against")
    col.add_argument("--port", type=int, default=22)
    col.add_argument("--command", default="show running-config", help="command that prints the config")
    col.add_argument("--device", help="device name (default: the host)")
    col.add_argument("--store", help="back up into this store instead of writing a file")
    col.add_argument("--out", help="write the config to this file")
    col.add_argument("--message", help="commit message when using --store")
    col.set_defaults(func=cmd_collect)

    pol = sub.add_parser("policy", help="list the compliance rules")
    pol.add_argument("-f", "--format", choices=report.FORMATS, default="text")
    pol.add_argument("-o", "--out", help="write to a file instead of stdout")
    pol.set_defaults(func=cmd_policy)

    m = sub.add_parser("measure", help="score the policy against the labelled sample and trap sets")
    m.add_argument("--samples", default="bench/samples", help="labelled sample configs directory")
    m.add_argument("--trap", default="bench/trap", help="regression trap directory")
    m.add_argument("--out", default="docs/results", help="output directory")
    m.add_argument("--no-figure", action="store_true", help="skip the matplotlib figure")
    m.set_defaults(func=cmd_measure)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
