"""Design documents and native blocked Kanban plans. No publication or launch rights."""

import fcntl
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

HOME = Path("/home/codefactory/.hermes")
ROOT = HOME / "cf-plans"
PROJECT = "p_8fca4e4f"
REPO = "lucamarchiol/code-factory-plus-pilot"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(data):
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text(value, low, high):
    require(
        type(value) == str
        and low <= len(value.strip()) <= high
        and not re.search(
            r"(?i)\x00|-----BEGIN .*PRIVATE|gh[pousr]_|github_pat_|\bsk-[a-zA-Z0-9]{10}|bearer\s+\S+|(?:password|token|secret)\s*[:=]",
            value,
        ),
        "invalid or sensitive field",
    )
    return value


def persist(folder, name, data):
    folder.mkdir(mode=0o700, exist_ok=True)
    require(
        folder.resolve() == folder.absolute() and not folder.stat().st_mode & 0o077,
        "unsafe storage",
    )
    path = folder / name
    with tempfile.NamedTemporaryFile(dir=folder) as t:
        t.write(data)
        t.flush()
        os.fsync(t.fileno())
        try:
            os.link(t.name, path)
        except FileExistsError:
            pass
    require(
        path.resolve() == path.absolute() and path.read_bytes() == data,
        "existing revision differs",
    )


def draft(folder, base, title, spec, instructions):
    require(re.fullmatch("[a-f0-9]{40}", base), "base")
    raw = encode(
        dict(
            project=PROJECT,
            repository=REPO,
            base=base,
            title=text(title, 5, 120),
            spec=text(spec, 100, 32000),
            instructions=text(instructions, 20, 12000),
        )
    )
    rev = sha(raw)
    persist(folder, rev + ".json", raw)
    return rev


def read(folder, revision, base):
    require(re.fullmatch("[a-f0-9]{64}", revision), "revision")
    path = folder / (revision + ".json")
    require(path.resolve() == path.absolute() and path.stat().st_size < 200000, "path")
    raw = path.read_bytes()
    data = json.loads(raw)
    require(
        sha(raw) == revision
        and data["base"] == base
        and data["project"] == PROJECT
        and data["repository"] == REPO,
        "revision or base changed",
    )
    return data


def confirmed(revision, shown, reply):
    return re.findall(r"(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])", shown) == [
        revision
    ] and bool(re.fullmatch(r"approvo (?:la )?specifica[.!]?", reply.strip(), re.I))


def settled_questions(db, sid, before):
    # Only the offer turn. A later human answer can start a fresh offer.
    rows = db.execute(
        "SELECT content FROM messages WHERE session_id=? AND id<? "
        "AND role='tool' AND tool_name='clarify' AND id>COALESCE(("
        "SELECT max(id) FROM messages WHERE session_id=? AND id<? AND role='user'),0)",
        (sid, before, sid, before),
    )
    for (raw,) in rows:
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return False
        if not isinstance(data, dict) or data.get("outcome") != "submitted":
            return False
        answers = data.get("responses")
        if not isinstance(answers, list) or not answers:
            return False
        for item in answers:
            if (
                not isinstance(item, dict)
                or item.get("status") != "answered"
                or item.get("user_response") in (None, "", [])
            ):
                return False
    return True


def receipt(revision):
    # Only a persisted human reply directly after a single-revision Architect turn.
    with closing(
        sqlite3.connect(
            "file:" + str(HOME / "profiles/software-architect/state.db") + "?mode=ro",
            uri=True,
        )
    ) as db:
        rows = db.execute(
            "select m.id,m.session_id,m.content from messages m join sessions s on s.id=m.session_id where s.source='local' and m.role='user' and lower(trim(m.content)) like 'approvo %' order by m.id desc limit 100"
        )
        for mid, sid, reply in rows:
            prev = db.execute(
                "select role,content,id from messages where session_id=? and id<? and role in ('assistant','user') order by id desc limit 1",
                (sid, mid),
            ).fetchone()
            if (
                not prev
                or prev[0] != "assistant"
                or not confirmed(revision, prev[1] or "", reply)
                or not settled_questions(db, sid, prev[2])
            ):
                continue
            tool = db.execute(
                "select role,tool_name,content from messages where session_id=? and id<? and role in ('user','tool') and (role='user' or tool_name in ('mcp__factory__save_design','mcp__factory__read_design')) order by id desc limit 1",
                (sid, prev[2]),
            ).fetchone()
            if tool and tool[0] == "tool" and revision in (tool[2] or ""):
                return mid
    return None


def graph(tickets):
    require(isinstance(tickets, list) and 1 <= len(tickets) <= 40, "ticket count")
    seen = set()
    for n, item in enumerate(tickets, 1):
        require(
            type(item) == dict and set(item) == {"title", "acceptance", "parents"},
            "ticket fields",
        )
        title = text(item["title"], 5, 120).strip().casefold()
        text(item["acceptance"], 15, 4000)
        parents = item["parents"]
        require(
            title not in seen
            and type(parents) == list
            and all(type(i) == int and 1 <= i < n for i in parents)
            and len(set(parents)) == len(parents),
            "duplicate or invalid dependencies",
        )
        seen.add(title)
    return tickets


def materialize(k, c, rev, tickets):
    ids = []
    for n, item in enumerate(graph(tickets), 1):
        key = f"cf-plan-{rev[:32]}-{n}"
        parents = [ids[p - 1] for p in item["parents"]]
        body = f"Spec: {rev}\n" + item["acceptance"]
        title = item["title"]
        old = [
            t
            for t in k.list_tasks(c, include_archived=True)
            if t.idempotency_key == key
        ]
        require(len(old) <= 1, "ambiguous")
        tid = (
            old[0].id
            if old
            else k.create_task(
                c,
                title=title,
                body=body,
                assignee="coder",
                created_by="orchestrator",
                initial_status="blocked",
                board="cf-pilot",
                project_id=PROJECT,
                parents=parents,
                workspace_kind="worktree",
                branch_name="cf/" + key,
                completion_contract=REPO,
                idempotency_key=key,
                max_retries=1,
            )
        )
        t = k.get_task(c, tid)
        require(
            t
            and t.project_id == PROJECT
            and t.body == body
            and t.title == title
            and t.assignee == "coder"
            and t.status == "blocked"
            and not t.current_run_id
            and t.completion_contract == REPO
            and t.branch_name == "cf/" + key
            and sorted(k.parent_ids(c, tid)) == sorted(parents),
            "reconcile card",
        )
        ids.append(tid)
    return ids


def development_reply(db, now):
    row = db.execute(
        """select m.id,m.session_id,m.content,m.timestamp from messages m join sessions s on s.id=m.session_id where s.source='local' and m.role='user' and m.active=1 and not m.compacted order by m.id desc limit 1"""
    ).fetchone()
    if not row:
        return None
    mid, sid, reply, at = row
    ok = re.fullmatch(
        r"Autorizzo lo sviluppo ([0-9a-f]{12})", (reply or "").strip(), re.I
    )
    if not ok or not 0 <= now - at <= 3600:
        return None
    prior = db.execute(
        """select role,content,tool_name,timestamp from messages where session_id=? and id<? and active=1 and not compacted and role in ('user','tool','assistant') order by id desc limit 2""",
        (sid, mid),
    ).fetchall()
    if len(prior) != 2:
        return None
    (role, shown, _, ts), (kind, raw, name, tt) = prior
    if (
        role != "assistant"
        or kind != "tool"
        or name != "mcp__factory__plan_tasks"
        or not tt <= ts <= at <= tt + 86400
    ):
        return None
    keys = re.findall(r"CFPLAN:([0-9a-f]{64}):([0-9a-f]{64})(?![0-9a-f])", raw or "")
    if len(keys) != 1:
        return None
    rev, key = keys[0]
    shown = shown or ""
    if (
        REPO not in shown
        or not re.search(r"\bdev\b", shown)
        or ok[1].lower() != key[:12]
        or re.findall(r"Autorizzo lo sviluppo ([0-9a-f]{12})(?![0-9a-f])", shown, re.I)
        != [key[:12]]
    ):
        return None
    return [rev, key, mid]


def approval_offer(design, items, ids):
    rev = sha(encode(design))
    cards = []
    for i, (item, tid) in enumerate(zip(items, ids), 1):
        cards.append(
            dict(
                id=tid,
                key=f"cf-plan-{rev[:32]}-{i}",
                parents=sorted(ids[j - 1] for j in item["parents"]),
                title=item["title"],
                body="Spec: " + rev + "\n" + item["acceptance"],
            )
        )
    key = sha(
        encode(
            dict(
                design=design,
                cards=cards,
                revision=rev,
                base=design["base"],
                repo=REPO,
                rid=1495563307,
                project=PROJECT,
                board="cf-pilot",
                branch="dev",
                develop=True,
            )
        )
    )
    return dict(
        cards=ids,
        status="blocked",
        started=False,
        receipt="CFPLAN:" + rev + ":" + key,
        repository=REPO,
        branch="dev",
        reply="Autorizzo lo sviluppo " + key[:12],
        instructions="Mostra attività e criteri, repository completo e ramo dev, effetto PR e merge protetto. Concludi con la frase reply esatta una volta. Attendi la risposta umana. Non richiamare plan_tasks dopo la conferma: il servizio verifica la risposta.",
    )


def register(server, role, board, status):
    def base():
        s = status()
        require(
            not s["errors"]
            and not s["stale"]
            and s["github"]["ok"]
            and s["project"] == PROJECT,
            "monitor unavailable",
        )
        return s["github"]["dev"]

    def save_design(title: str, spec: str, instructions: str):
        """Versiona bozza Markdown e istruzioni di progetto. Non avvia lo sviluppo."""
        b = base()
        rev = draft(ROOT, b, title, spec, instructions)
        read(ROOT, rev, b)
        return dict(revision=rev, base=b, state="draft", title=title)

    def read_design(revision: str = ""):
        """Senza argomento elenca le ultime bozze; con revisione legge documenti e approvazione per pianificazione."""
        b = base()
        if not revision:
            rows = []
            for path in sorted(
                ROOT.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True
            )[:20]:
                if not re.fullmatch("[0-9a-f]{64}", path.stem):
                    continue
                try:
                    d = read(ROOT, path.stem, b)
                except ValueError:
                    continue
                rows.append(
                    dict(
                        title=d["title"],
                        revision=path.stem,
                        approved_for_plan=bool(receipt(path.stem)),
                    )
                )
            return rows
        d = read(ROOT, revision, b)
        return dict(d, revision=revision, approved_for_plan=bool(receipt(revision)))

    def plan_tasks(revision: str, tickets: list[dict]):
        """Solo pianificazione approvata. Card bloccate: title, acceptance e parents (indici precedenti da 1). Nessuna pubblicazione."""
        b = base()
        design = read(ROOT, revision, b)
        mid = receipt(revision)
        if not mid:
            return dict(cards=[], status="approval_required", started=False)
        graph(tickets)
        with (ROOT / "plan.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            persist(
                ROOT,
                revision + ".plan",
                encode(dict(revision=revision, approval=mid, tickets=tickets)),
            )
            with board() as (k, c):
                ids = materialize(k, c, revision, tickets)
        return approval_offer(design, tickets, ids)

    if role in ("software-architect", "orchestrator"):
        server.tool()(read_design)
    if role == "software-architect":
        server.tool()(save_design)
    if role == "orchestrator":
        server.tool()(plan_tasks)
