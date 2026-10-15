"""Local-first SQLite CLI for behavioral interview stories."""
from __future__ import annotations
import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from .seed_questions import CATEGORY_LABELS, SEED_QUESTIONS

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "interview_bank.sqlite3"
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS questions (
 id INTEGER PRIMARY KEY, category TEXT NOT NULL, question_text TEXT NOT NULL,
 is_seed_question INTEGER NOT NULL DEFAULT 0 CHECK(is_seed_question IN (0,1)),
 created_at TEXT NOT NULL, UNIQUE(category, question_text));
CREATE TABLE IF NOT EXISTS stories (
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, situation TEXT NOT NULL DEFAULT '',
 task TEXT NOT NULL DEFAULT '', action TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '',
 tags TEXT NOT NULL DEFAULT '[]', source_answer TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS question_story_map (
 id INTEGER PRIMARY KEY, question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
 story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
 fit_score INTEGER CHECK(fit_score IS NULL OR fit_score BETWEEN 1 AND 5),
 created_at TEXT NOT NULL, UNIQUE(question_id,story_id));
CREATE TABLE IF NOT EXISTS answer_log (
 id INTEGER PRIMARY KEY, question_id INTEGER REFERENCES questions(id) ON DELETE SET NULL,
 raw_question_text TEXT NOT NULL, story_id INTEGER REFERENCES stories(id) ON DELETE SET NULL,
 final_answer_text TEXT NOT NULL DEFAULT '', was_edited_by_me INTEGER NOT NULL DEFAULT 0,
 needs_new_story INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_question_story_question ON question_story_map(question_id);
CREATE INDEX IF NOT EXISTS idx_question_story_story ON question_story_map(story_id);
"""
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def connect(db_path=None):
    path=Path(db_path or os.environ.get("INTERVIEW_BANK_DB", DEFAULT_DB)).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    db=sqlite3.connect(path); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON"); db.executescript(SCHEMA)
    with db:
        stamp=now()
        for category, items in SEED_QUESTIONS.items():
            db.executemany("INSERT OR IGNORE INTO questions(category,question_text,is_seed_question,created_at) VALUES(?,?,1,?)", [(category,q,stamp) for q in items])
    return db
def cmd_init(a):
    with connect(a.db) as db: n=db.execute("SELECT count(*) FROM questions WHERE is_seed_question=1").fetchone()[0]
    print(f"Story bank ready: {n} seed questions in {a.db or os.environ.get('INTERVIEW_BANK_DB', DEFAULT_DB)}")
def cmd_questions(a):
    with connect(a.db) as db:
        rows=db.execute("SELECT q.id,q.category,q.question_text,count(m.id) story_count FROM questions q LEFT JOIN question_story_map m ON m.question_id=q.id GROUP BY q.id ORDER BY q.is_seed_question DESC,q.id").fetchall()
    if a.interactive:
        for r in rows:
            print(f"\n[{r['id']}] {CATEGORY_LABELS.get(r['category'],r['category'])} (stories: {r['story_count']})\n{r['question_text']}")
            if input("Enter for next, q to quit: ").strip().lower()=="q": break
        return
    size=max(1,a.page_size); pages=max(1,(len(rows)+size-1)//size); page=min(max(1,a.page),pages)
    for r in rows[(page-1)*size:page*size]: print(f"{r['id']:>3}. [{r['category']}] {r['question_text']} (linked stories: {r['story_count']})")
    print(f"Page {page}/{pages}; use --page {min(page+1,pages)} for the next page.")
def cmd_coverage(a):
    with connect(a.db) as db:
        rows=db.execute("SELECT q.id,q.category,q.question_text,count(m.id) story_count FROM questions q LEFT JOIN question_story_map m ON m.question_id=q.id WHERE q.is_seed_question=1 GROUP BY q.id ORDER BY q.id").fetchall()
    missing=[r for r in rows if not r['story_count']]; covered=len(rows)-len(missing)
    print(f"Behavioral question coverage: {covered}/{len(rows)} covered ({covered*100/len(rows) if rows else 0:.0f}%)")
    print(f"Questions with linked stories: {covered} | Questions still uncovered: {len(missing)}")
    if missing:
        print("\nUncovered questions:")
        for r in missing: print(f"  {r['id']:>3}. [{r['category']}] {r['question_text']}")
    else: print("\nAll seed questions have at least one linked story.")
def ask(label): return input(label+": ").strip()
def cmd_add_story(a):
    print("Write only your own real experience. No story content is generated for you.")
    title=ask("Short story title")
    if not title: raise SystemExit("A title is required.")
    situation=ask("Situation"); task=ask("Task"); action=ask("Action"); result=ask("Result")
    tags=[t.strip() for t in ask("Competency tags (comma-separated)").split(",") if t.strip()]
    source="\n\n".join(x for x in (situation,task,action,result) if x); stamp=now()
    with connect(a.db) as db:
        sid=db.execute("INSERT INTO stories(title,situation,task,action,result,tags,source_answer,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",(title,situation,task,action,result,json.dumps(tags,ensure_ascii=False),source,stamp,stamp)).lastrowid
        ids=[v.strip() for v in ask("Question IDs to link now (comma-separated; blank to skip)").split(",") if v.strip()]
        for qid in ids: db.execute("INSERT OR IGNORE INTO question_story_map(question_id,story_id,created_at) VALUES(?,?,?)",(int(qid),sid,stamp))
    print(f"Saved story {sid}: {title}")
def cmd_stories(a):
    with connect(a.db) as db: rows=db.execute("SELECT id,title,tags FROM stories ORDER BY id").fetchall()
    if not rows: print("No stories yet."); return
    for r in rows: print(f"{r['id']:>3}. {r['title']}  tags={', '.join(json.loads(r['tags']))}")
def cmd_link(a):
    if a.score is not None and not 1<=a.score<=5: raise SystemExit("--score must be from 1 to 5.")
    with connect(a.db) as db: db.execute("INSERT INTO question_story_map(question_id,story_id,fit_score,created_at) VALUES(?,?,?,?) ON CONFLICT(question_id,story_id) DO UPDATE SET fit_score=excluded.fit_score",(a.question_id,a.story_id,a.score,now()))
    print(f"Linked story {a.story_id} to question {a.question_id}.")
def cmd_add_question(a):
    with connect(a.db) as db: qid=db.execute("INSERT INTO questions(category,question_text,is_seed_question,created_at) VALUES(?,?,0,?)",(a.category,a.text.strip(),now())).lastrowid
    print(f"Saved application question variant {qid}.")
def cmd_export(a):
    with connect(a.db) as db:
        questions=[dict(r) for r in db.execute("SELECT * FROM questions ORDER BY id")]
        stories=[dict(r) for r in db.execute("SELECT * FROM stories ORDER BY id")]
        links=[dict(r) for r in db.execute("SELECT * FROM question_story_map ORDER BY question_id,story_id")]
    for s in stories: s['tags']=json.loads(s['tags'])
    for q in questions: q['is_seed_question']=bool(q['is_seed_question'])
    output=Path(a.output).expanduser(); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({'exported_at':now(),'questions':questions,'stories':stories,'question_story_map':links},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f"Exported {len(stories)} stories, {len(questions)} questions and {len(links)} links to {output}")
def build_parser():
    p=argparse.ArgumentParser(description="Local SQLite behavioral interview story bank"); p.add_argument('--db',help='SQLite path (or INTERVIEW_BANK_DB)'); sub=p.add_subparsers(dest='command',required=True)
    x=sub.add_parser('init',help='seed the 100 canonical questions'); x.set_defaults(func=cmd_init)
    x=sub.add_parser('questions',help='browse questions, one per page by default'); x.add_argument('--page',type=int,default=1); x.add_argument('--page-size',type=int,default=1); x.add_argument('--interactive',action='store_true'); x.set_defaults(func=cmd_questions)
    x=sub.add_parser('coverage',help='report seed-question story coverage'); x.set_defaults(func=cmd_coverage)
    x=sub.add_parser('add-story',help='interactively enter your own STAR story'); x.set_defaults(func=cmd_add_story)
    x=sub.add_parser('stories',help='list stories you can reuse'); x.set_defaults(func=cmd_stories)
    x=sub.add_parser('link',help='reuse an existing story for a question'); x.add_argument('question_id',type=int); x.add_argument('story_id',type=int); x.add_argument('--score',type=int); x.set_defaults(func=cmd_link)
    x=sub.add_parser('add-question',help='save an application question variant'); x.add_argument('category',choices=tuple(CATEGORY_LABELS)); x.add_argument('text'); x.set_defaults(func=cmd_add_question)
    x=sub.add_parser('export',help='export questions, stories and links to JSON'); x.add_argument('--output',default='data/interview_bank_export.json'); x.set_defaults(func=cmd_export)
    return p
def main(argv=None):
    a=build_parser().parse_args(argv)
    try: a.func(a)
    except (sqlite3.IntegrityError,ValueError) as e:
        print(f"Error: {e}",file=sys.stderr); raise SystemExit(2) from e
if __name__=='__main__': main()
