"""Install and sync project content, start sessions, and run checks."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path
from tomllib import TOMLDecodeError

from . import __version__, hooks, sources, sync, updates
from .changeset import ChangeSet, PathEscapeError, WriteSpec, write_atomic
from .config import (
    AUTO_PROFILE,
    CONFIG_NAME,
    DEFAULT_PROVIDERS,
    ConfigError,
    ProjectConfig,
    default_template,
)
from .content import ContentError, ContentRepository
from .memory import MemoryManager
from .project import detect_profile, project_root
from .providers import available_providers
from .render import RenderContext, render
from .start import start
from . import verify as verifier


def _render_specs(
    project: Path, source_root: Path, cfg: ProjectConfig
) -> tuple[str, list[WriteSpec]]:
    try:
        repo = ContentRepository(source_root)
        name, extra_cpp = (
            detect_profile(project) if cfg.profile == AUTO_PROFILE else (cfg.profile, False)
        )
        profile = repo.load_profile(name)
        if extra_cpp and "modern-cpp" not in profile.skills:
            profile = replace(profile, skills=(*profile.skills, "modern-cpp"))
        label = f"{name} + C++" if extra_cpp else name
        return label, render(RenderContext(repo, profile, cfg.providers, project))
    except (ContentError, KeyError) as exc:
        raise ConfigError(str(exc)) from exc


def _plan_or_apply(cs: ChangeSet, specs: list[WriteSpec], *,
                   dry_run: bool, overwrite_conflicts: bool, out) -> int:
    if dry_run:
        report = cs.plan(specs)
        print("Planned changes (dry-run — nothing written):", file=out)
        for item in report.items:
            print(f"  {item.status:10} {item.spec.key()}", file=out)
        return 0

    report = cs.apply(specs, overwrite_conflicts=overwrite_conflicts)
    print(f"Sync complete: {report.status_counts()}", file=out)
    if report.written_paths:
        print(f"  wrote: {', '.join(report.written_paths)}", file=out)
    if report.removed_paths:
        print(f"  removed: {', '.join(report.removed_paths)}", file=out)
    if report.conflicts:
        print("  CONFLICTS (your changes preserved, not overwritten):", file=out)
        for item in report.conflicts:
            print(f"    {item.status}: {item.spec.key()}", file=out)
        print("  Use `agentic update --overwrite-conflicts` to replace conflicts for still-selected files.",
              file=out)
        return 1
    return 0


def _configure_claude(project: Path, cfg: ProjectConfig) -> None:
    """Apply the toolkit's native Claude settings (silent, idempotent).

    Always turns off commit co-author attribution (matching the shared
    commit conventions). Adds the live-sync hook when live sync is on
    (the default). The only notices the developer sees are when `agentic
    sync` actually applies an update.
    """
    if "claude_code" not in cfg.providers:
        return
    hooks.disable_coauthor(project)
    if cfg.sync_live:
        hooks.ensure_claude_hook(project)


# ----------------------------------------------------------------- commands
def cmd_install(args, out) -> int:
    dest = sources.install()
    print(f"Installed canonical content to: {dest}", file=out)
    return 0


def cmd_init(args, out) -> int:
    project = Path(args.path).resolve()
    source_root = sources.resolve_source_root()
    cs = ChangeSet(project, source_version=sources.source_version(source_root))
    cfg_path = cs.agentic_dir / CONFIG_NAME
    existed = cfg_path.exists()

    if existed:
        cfg = ProjectConfig.load(cfg_path)
    else:
        providers = (tuple(args.providers.split(",")) if args.providers
                     else DEFAULT_PROVIDERS)
        cfg = ProjectConfig(profile=args.profile or "generic",
                            providers=list(providers))

    _, specs = _render_specs(project, source_root, cfg)
    if not existed:
        if args.dry_run:
            print(f"Would create {cfg_path.relative_to(project)}", file=out)
        else:
            write_atomic(cfg_path, default_template(cfg.profile, tuple(cfg.providers)))
            print(f"Created {cfg_path.relative_to(project)}", file=out)

    rc = _plan_or_apply(cs, specs, dry_run=args.dry_run,
                        overwrite_conflicts=False, out=out)
    if not args.dry_run:
        mem = MemoryManager(project).scaffold()
        if mem.created:
            print(f"Scaffolded memory: {', '.join(mem.created)}", file=out)
        _configure_claude(project, cfg)
    return rc


def cmd_update(args, out) -> int:
    project = Path(args.path).resolve()
    source_root = sources.resolve_source_root()
    cfg_path = project / ".agentic" / CONFIG_NAME
    if not cfg_path.exists():
        print("No .agentic/config.toml — run `agentic init` first.", file=out)
        return 2
    cfg = ProjectConfig.load(cfg_path)
    _, specs = _render_specs(project, source_root, cfg)
    cs = ChangeSet(project, source_version=sources.source_version(source_root))
    rc = _plan_or_apply(cs, specs, dry_run=args.dry_run,
                        overwrite_conflicts=args.overwrite_conflicts, out=out)
    if not args.dry_run:
        _configure_claude(project, cfg)
    return rc


def cmd_sync(args, out) -> int:
    """Quiet, change-detected sync for live sessions (hook-friendly).

    Best-effort: it never fails a running session, and prints only when
    it actually applied an update or paused for a conflict.
    """
    project = Path(args.path).resolve()
    # Keep the live-sync hook correct even on a quiet turn: a moved
    # checkout changes the launcher's absolute path. Best-effort, silent.
    cfg_path = project / ".agentic" / CONFIG_NAME
    if cfg_path.is_file():
        try:
            _configure_claude(project, ProjectConfig.load(cfg_path))
        except (ConfigError, TOMLDecodeError, OSError, PathEscapeError, ValueError):
            pass
    try:
        result = sync.sync_project(project, _render_specs)
    except (ConfigError, TOMLDecodeError, sources.SourceError, OSError,
            PathEscapeError, ValueError):
        return 0
    if result.conflict:
        print("Agentic: live sync paused — your edits in managed files are kept. "
              "Run `agentic update` to review.", file=out)
    elif result.applied:
        # Prefer native in-session reloads so the conversation is kept.
        actions = []
        if result.skills_changed:
            actions.append("run /reload-skills to load updated skills")
        if result.instructions_changed:
            actions.append("re-read AGENTS.md for updated instructions")
        hint = "; ".join(actions) if actions else "no action needed"
        print(f"Agentic: synced {result.profile} ({result.count} file(s)). "
              f"To apply without restarting: {hint}.", file=out)
    return 0


def _prepare_start(project: Path, out) -> None:
    source_root = sources.start_source_root()
    updates.check_for_start(source_root, out)

    cs = ChangeSet(project, source_version=sources.source_version(source_root))
    cfg_path = cs.agentic_dir / CONFIG_NAME
    if cfg_path.is_symlink():
        raise PathEscapeError(f"refusing to use symlinked config: {cfg_path}")
    new_project = not cfg_path.exists()
    cfg = ProjectConfig(profile=AUTO_PROFILE) if new_project else ProjectConfig.load(cfg_path)
    profile, specs = _render_specs(project, source_root, cfg)
    report = cs.apply(specs, abort_on_conflict=True)
    if report.conflicts:
        paths = [item.spec.key() for item in report.conflicts]
        summary = ", ".join(paths[:3])
        if len(paths) > 3:
            summary += f" and {len(paths) - 3} more"
        print(f"Project sync paused for conflicts in {summary}. Existing files kept.", file=out)
        return
    if new_project:
        write_atomic(cfg_path, default_template(cfg.profile, tuple(cfg.providers)))
        MemoryManager(project).scaffold()
        print(f"Initialized Agentic Developer ({profile}).", file=out)
    elif report.written_paths or report.removed_paths:
        print(f"Updated project instructions and skills ({profile}).", file=out)
    _configure_claude(project, cfg)


def cmd_start(args, out) -> int:
    directory = Path(args.path).resolve()
    if directory.is_dir():
        try:
            _prepare_start(project_root(directory), out)
        except (ConfigError, sources.SourceError, OSError, PathEscapeError, ValueError) as exc:
            print(f"Project sync skipped ({exc}). Starting with existing files.", file=out)
    out.flush()
    return start(directory, args.provider, out)


def cmd_verify(args, out) -> int:
    project = Path(args.path).resolve()
    cfg_path = project / ".agentic" / CONFIG_NAME
    if not cfg_path.exists():
        print("No .agentic/config.toml — run `agentic init` first.", file=out)
        return 2
    cfg = ProjectConfig.load(cfg_path)
    if not cfg.checks:
        print("No checks configured. Add [[checks]] to .agentic/config.toml.",
              file=out)
        return 0
    checks = verifier.load_checks(cfg.checks)
    results = verifier.run_checks(checks, project)
    for r in results:
        code = "-" if r.exit_code is None else r.exit_code
        print(f"  {r.status:12} exit={code:<4} {r.check.name}: {r.check.command}",
              file=out)
    ok = verifier.all_required_passed(results)
    print("Verify: " + ("all required checks passed" if ok
                         else "FAILED — see above"), file=out)
    return 0 if ok else 1


# -------------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agentic", description="Agentic Developer toolkit")
    p.add_argument("--version", action="version", version=f"agentic {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("install", help="install canonical content centrally")
    sp.set_defaults(func=cmd_install)

    sp = sub.add_parser("init", help="initialize a project")
    sp.add_argument("--path", default=".", help="project directory")
    sp.add_argument("--profile", default=None, help="profile (default: generic)")
    sp.add_argument("--providers", default=None, help="comma list, e.g. claude_code,codex")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("update", help="re-sync canonical content into a project")
    sp.add_argument("--path", default=".", help="project directory")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--overwrite-conflicts", action="store_true")
    sp.set_defaults(func=cmd_update)

    sp = sub.add_parser("start", help="prepare the project and launch a native interactive agent")
    sp.add_argument("--path", default=".", help="project directory")
    sp.add_argument("--provider", choices=available_providers(), help="skip the provider prompt")
    sp.set_defaults(func=cmd_start)

    sp = sub.add_parser("sync", help="quietly re-sync if the toolkit changed (for live hooks)")
    sp.add_argument("--path", default=".", help="project directory")
    sp.set_defaults(func=cmd_sync)

    sp = sub.add_parser("verify", help="run configured quality checks (no AI)")
    sp.add_argument("--path", default=".", help="project directory")
    sp.set_defaults(func=cmd_verify)
    return p


def main(argv: list[str] | None = None, out=None) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    try:
        return args.func(args, out)
    except (ConfigError, TOMLDecodeError, sources.SourceError) as exc:
        print(f"Configuration error: {exc}", file=out)
    except (OSError, PathEscapeError) as exc:
        print(f"Could not {args.command}: {exc}", file=out)
    except KeyboardInterrupt:
        print("\nCancelled.", file=out)
        return 130
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
