import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import settings
from app.connectors import registry
from app.connectors.base import Context
from app.db.models import SeenEvent, Workflow
from app.db.session import SessionLocal
from app.engine.executor import run_workflow

logger = logging.getLogger("area.hooks")
stop_signal = threading.Event()


def is_new_event(session: Session, hook_id: str, event_id: str) -> bool:
    session.add(SeenEvent(hook_id=hook_id, event_id=event_id))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return False
    return True


def check_workflow(session: Session, workflow: Workflow, now: datetime) -> int:
    if not workflow.nodes or workflow.nodes[0].kind != "trigger":
        return 0
    trigger = workflow.nodes[0]
    action = registry.get_action(trigger.service or "", trigger.name or "")
    if action is None:
        logger.warning("workflow %s: unknown trigger %s.%s", workflow.id, trigger.service, trigger.name)
        return 0
    errors = action.validate(trigger.parameters)
    if errors:
        logger.warning("workflow %s: invalid trigger: %s", workflow.id, ", ".join(errors))
        return 0
    events = action.check(trigger.parameters, Context(user_id=workflow.user_id, now=now))
    started = 0
    for event in events:
        if is_new_event(session, f"workflow:{workflow.id}", event.id):
            run = run_workflow(session, workflow, event.data)
            logger.info("workflow %s triggered by %s: %s", workflow.id, event.id, run.status)
            started += 1
    return started


def poll_once(now: datetime | None = None) -> int:
    if now is None:
        now = datetime.now(ZoneInfo(settings.TIMEZONE))
    started = 0
    with SessionLocal() as session:
        workflow_ids = session.scalars(select(Workflow.id).where(Workflow.enabled)).all()
        for workflow_id in workflow_ids:
            workflow = session.get(Workflow, workflow_id)
            try:
                started += check_workflow(session, workflow, now)
            except Exception:
                session.rollback()
                logger.exception("hook failed for workflow %s", workflow_id)
    return started


def run_forever() -> None:
    logger.info("hooks started, polling every %s s", settings.HOOKS_POLL_SECONDS)
    while not stop_signal.is_set():
        try:
            poll_once()
        except Exception:
            logger.exception("hooks poll failed")
        stop_signal.wait(settings.HOOKS_POLL_SECONDS)


def start() -> threading.Thread:
    stop_signal.clear()
    thread = threading.Thread(target=run_forever, name="hooks", daemon=True)
    thread.start()
    return thread


def stop() -> None:
    stop_signal.set()
