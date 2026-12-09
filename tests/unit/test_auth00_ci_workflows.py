#!/usr/bin/env python3
"""AUTH-00 CI-workflow contexts: job-level env недоступные контексты.

Класс известного дефекта CI-SERVICES-ENV (f6cca74): ссылка
`${{ job.services.postgres.ports[5432] }}` в job-level `env` приводит к
отклонению workflow при валидации («Unrecognized named-value: 'job'»),
run помечается failure без запуска единственного job («failure без jobs»).
Runner строит jobs.<job_id>.env до старта сервисных контейнеров, поэтому
контексты job/runner/steps/env на этом уровне недоступны by design
(github community discussion #25603).

Правила (docs.github.com — contexts availability):

  jobs.<job_id>.env               : github needs strategy matrix vars secrets inputs
  jobs.<job_id>.services.<id>.env : github needs strategy matrix vars inputs

Контексты job / runner / steps / env на этих уровнях запрещены.
На уровне шагов (steps.env/run/with) контекст job доступен — там
использовать job.services можно и нужно.

Только stdlib. Находит все workflow-файлы .github/workflows/*.yml плюс
любые workflow-подобные копии в репозитории (файл с runs-on: и jobs:).
Структура парсится с fail-loud: неизвестная форма env-блока — ошибка
теста, а не молчаливый пропуск.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

WORKFLOWS_DIR = ROOT / ".github" / "workflows"
SKIP_DIRS = {".git", "node_modules", ".next", "__pycache__", ".venv", "venv"}

# Таблица contexts availability (docs.github.com actions contexts)
JOB_ENV_ALLOWED = {"github", "needs", "strategy", "matrix", "vars", "secrets", "inputs"}
JOB_ENV_FORBIDDEN = {"job", "runner", "steps", "env"}
SVC_ENV_ALLOWED = {"github", "needs", "strategy", "matrix", "vars", "inputs"}
SVC_ENV_FORBIDDEN = {"job", "runner", "steps", "secrets"}

EXPR_RE = re.compile(r"\{\{(.*?)\}\}")
WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _contexts(text: str) -> set[str]:
    found: set[str] = set()
    for m in EXPR_RE.finditer(text):
        for w in WORD_RE.finditer(m.group(1)):
            found.add(w.group(0))
    return found


def discover_workflows() -> list[Path]:
    """Все workflow-файлы: обязательный каталог .github/workflows плюс
    workflow-подобные копии (runs-on: + jobs:) в остальном репозитории."""
    files: list[Path] = []
    files.extend(sorted(WORKFLOWS_DIR.glob("*.yml")))
    seen = {f.resolve() for f in files}
    for p in sorted(ROOT.rglob("*.y*ml")):
        if p.suffix not in (".yml", ".yaml") or ".git" in p.parts:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.resolve() in seen:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "runs-on:" in text and re.search(r"^jobs:\s*$", text, re.M):
            files.append(p)
    return files


def _read_block(lines: list[str], start: int, key_indent: int):
    """Блок ключей под `env:` на отступе key_indent.

    Возвращает (keys, next_index). keys — список (line_no, key, value).
    Fail-loud: строка с отступом между key_indent и key_indent+2 внутри
    блока считается неизвестной формой и вызывает ValueError.
    """
    keys: list[tuple[int, str, str]] = []
    i = start + 1
    n = len(lines)
    while i < n:
        line = lines[i]
        if line.strip() == "":
            i += 1
            continue
        ind = _indent(line)
        if ind < key_indent + 2:
            break
        if ind > key_indent + 2:
            # многострочное значение предыдущего ключа (| или >-)
            keys[-1] = (keys[-1][0], keys[-1][1], keys[-1][2] + " " + line.strip())
            i += 1
            continue
        if ":" not in line:
            raise ValueError(f"строка {i + 1}: ключ без ':' в env-блоке: {line!r}")
        key, _, value = line.strip().partition(":")
        keys.append((i + 1, key.strip(), value.strip()))
        i += 1
    if not keys:
        raise ValueError(f"строка {start + 1}: env-блок без ключей")
    return keys, i


def scan_workflow(path: Path):
    """Возвращает (job_env_violations, svc_env_violations).

    Нарушение: (line_no, key, forbidden_contexts, value).
    Структурные ошибки — ValueError (fail-loud).
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    job_env_violations: list[tuple[int, str, set[str], str]] = []
    svc_env_violations: list[tuple[int, str, set[str], str]] = []
    n = len(lines)

    jobs_start = None
    for idx, line in enumerate(lines):
        if re.match(r"^jobs:\s*$", line):
            jobs_start = idx + 1
            break
    if jobs_start is None:
        raise ValueError("нет секции jobs: на верхнем уровне")

    i = jobs_start
    while i < n:
        line = lines[i]
        if line.strip() == "" or line.lstrip().startswith("#"):
            i += 1
            continue
        ind = _indent(line)
        if ind == 0:
            break  # конец секции jobs
        if ind == 2:
            job_name = line.strip().rstrip(":")
            # тело job: ключи на отступе 4
            j = i + 1
            section = None  # None | 'services' | 'steps' | other-name
            while j < n:
                bline = lines[j]
                if bline.strip() == "" or bline.lstrip().startswith("#"):
                    j += 1
                    continue
                bind = _indent(bline)
                if bind <= 2:
                    break  # следующий job или конец jobs
                if bind == 4:
                    stripped = bline.strip()
                    if stripped == "env:":
                        keys, j = _read_block(lines, j, 4)
                        joined = " ".join(v for _, _, v in keys)
                        ctxs = _contexts(joined)
                        forbidden = ctxs & JOB_ENV_FORBIDDEN
                        if forbidden:
                            for ln, key, value in keys:
                                job_env_violations.append((ln, key, forbidden, value))
                        section = None
                        continue
                    if stripped == "services:":
                        section = "services"
                        j += 1
                        continue
                    if stripped == "steps:":
                        section = "steps"
                        j += 1
                        continue
                    section = stripped
                    j += 1
                    continue
                if section == "services" and bind == 8 and bline.strip() == "env:":
                    keys, j = _read_block(lines, j, 8)
                    joined = " ".join(v for _, _, v in keys)
                    ctxs = _contexts(joined)
                    forbidden = ctxs & SVC_ENV_FORBIDDEN
                    if forbidden:
                        for ln, key, value in keys:
                            svc_env_violations.append((ln, key, forbidden, value))
                    continue
                if section == "steps" and bind <= 4:
                    section = None
                j += 1
            i = j
            continue
        raise ValueError(f"строка {i + 1}: неожидаемый отступ {ind} в секции jobs: {line!r}")
    return job_env_violations, svc_env_violations


class CiWorkflowContextTests(unittest.TestCase):
    """Контексты GitHub Actions в job-level env должны быть доступными."""

    def test_workflow_inventory(self):
        files = discover_workflows()
        rel = [f.relative_to(ROOT).as_posix() for f in files]
        self.assertGreaterEqual(
            len(files), 40, "мало workflow-файлов, discovery сломан: " + repr(rel)
        )
        for expected in (
            ".github/workflows/auth14.yml",
            ".github/workflows/pgv_png_fix.yml",
            ".github/workflows/pgv_png_overflow.yml",
            ".github/workflows/auth00.yml",
        ):
            self.assertIn(expected, rel)

    def test_job_level_env_uses_only_available_contexts(self):
        problems = []
        for path in discover_workflows():
            rel = path.relative_to(ROOT).as_posix()
            try:
                violations, _ = scan_workflow(path)
            except ValueError as exc:
                problems.append(f"{rel}: структура не распознана: {exc}")
                continue
            for line_no, key, forbidden, value in violations:
                problems.append(
                    f"{rel}:{line_no}: job-level env '{key}' использует "
                    f"недоступные контексты {sorted(forbidden)}: {value[:120]}"
                )
        self.assertEqual(
            problems, [], "job-level env с недоступными контекстами:\n" + "\n".join(problems)
        )

    def test_service_env_uses_only_available_contexts(self):
        problems = []
        for path in discover_workflows():
            rel = path.relative_to(ROOT).as_posix()
            try:
                _, violations = scan_workflow(path)
            except ValueError as exc:
                problems.append(f"{rel}: структура не распознана: {exc}")
                continue
            for line_no, key, forbidden, value in violations:
                problems.append(
                    f"{rel}:{line_no}: services.<id>.env '{key}' использует "
                    f"недоступные контексты {sorted(forbidden)}: {value[:120]}"
                )
        self.assertEqual(
            problems, [], "service env с недоступными контекстами:\n" + "\n".join(problems)
        )


class Auth02RestartDurabilityContractTests(unittest.TestCase):
    """AUTH-00 контракт рестарт-пробы AUTH-02 (CI-REDFIX, 09.12.2026).

    Найденный дефект: шаг «Restart PostgreSQL service» делал
    ``docker restart`` сервисного контейнера runner'а. На GitHub-hosted
    runner'ах после такого рестарта published endpoint
    127.0.0.1:<port> не восстанавливается вовсе (не «позже», а никогда:
    run #135 коммита 7deeaaf8, обе матрицы postgres 16/18 — readiness
    не вернулась ни за одну из 480 попыток бюджета 120s; до deadline-
    фикса та же стена падала на ~10s). docker restart возвращает
    управление при старте контейнерного процесса, а доступность
    опубликованного порта на runner'е — не его контракт.

    Контракт: рестарт-проба запускает СОБСТВЕННЫЙ одноразовый сервер
    PostgreSQL (pgserver, прецедент scripts/authcert и green-прецедент
    pgv_png_ssr на CI) и перезапускает РЕАЛЬНЫЙ процесс СУБД внутри
    шага: stop (fast shutdown postmaster'а) -> start -> readiness ->
    durability verify. Сервисный контейнер job'а продолжает
    обслуживать verify_postgres.py и mutation_rehearsal.py; контейнер
    вообще не рестартует."""

    WORKFLOW = ROOT / ".github" / "workflows" / "auth02.yml"
    REQUIREMENTS = ROOT / "scripts" / "auth02" / "requirements.txt"

    @staticmethod
    def _executable_lines(path: Path) -> list[str]:
        """Исполнимые строки YAML (полн line-комментарии выброшены).

        Контракт -- про исполнимые команды: поясняющие комментарии в
        workflow не запускают контейнеры и не должны ронять контрактный
        тест (шаг roundtrip сам документирует, почему контейнер не
        рестартует)."""
        lines = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            lines.append(line)
        return lines

    def test_auth02_workflow_never_restarts_the_service_container(self):
        text = "\n".join(self._executable_lines(self.WORKFLOW))
        self.assertNotIn(
            "docker restart",
            text,
            "auth02.yml: рестарт сервисного контейнера через docker restart "
            "не восстанавливает published port на GitHub-hosted runner'ах "
            "(см. докстринг класса); рестартовать СУБД должен сам probe",
        )

    def test_auth02_restart_probe_is_a_self_managed_roundtrip_step(self):
        lines = self._executable_lines(self.WORKFLOW)
        text = "\n".join(lines)
        roundtrip_steps = [
            line.strip() for line in lines
            if "restart_probe.py roundtrip" in line
        ]
        self.assertEqual(
            len(roundtrip_steps), 1,
            "auth02.yml: ожидается ровно один шаг самостоятельного "
            "рестарт-пробного roundtrip (seed->restart->verify в одном "
            "шаге), найдено: " + repr(roundtrip_steps),
        )
        self.assertIn("--state", roundtrip_steps[0])
        # Прежний три-шаговый путь (seed -> рестарт контейнера -> verify)
        # больше не участвует в workflow.
        for legacy in ("restart_probe.py seed", "restart_probe.py verify"):
            self.assertNotIn(
                legacy, text,
                f"auth02.yml: устаревший шаг {legacy!r} должен быть заменён "
                "на roundtrip",
            )

    def test_auth02_requirements_declare_pgserver(self):
        text = self.REQUIREMENTS.read_text(encoding="utf-8")
        declared = [
            line.strip() for line in text.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        pgserver_lines = [line for line in declared if "pgserver" in line]
        self.assertEqual(
            pgserver_lines, ["pgserver"],
            "scripts/auth02/requirements.txt: roundtrip использует "
            "pgserver (прецедент scripts/authcert/requirements.txt); "
            "найдено: " + repr(pgserver_lines),
        )


if __name__ == "__main__":
    unittest.main()
