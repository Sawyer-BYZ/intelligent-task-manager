import json
from datetime import datetime
from sqlalchemy.orm import Session
from . import models, schemas

def _tags_to_text(tags):
    if tags is None:
        return None
    return json.dumps(tags, ensure_ascii=False)

def _text_to_tags(text):
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return None

def create_task(db: Session, task_in: schemas.TaskCreate) -> models.Task:
    now = datetime.utcnow()
    task = models.Task(
        title=task_in.title,
        description=task_in.description,
        status=task_in.status,
        priority=task_in.priority,
        tags=_tags_to_text(task_in.tags),
        due_at=task_in.due_at,
        created_at=now,
        updated_at=now,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

def get_task(db: Session, task_id: int):
    return db.query(models.Task).filter(models.Task.id == task_id).first()

def list_tasks(db: Session, skip: int = 0, limit: int = 50):
    return db.query(models.Task).order_by(models.Task.created_at.desc()).offset(skip).limit(limit).all()

def update_task(db: Session, task: models.Task, patch: schemas.TaskUpdate) -> models.Task:
    data = patch.dict(exclude_unset=True)

    if "tags" in data:
        task.tags = _tags_to_text(data["tags"])
        data.pop("tags")

    for k, v in data.items():
        setattr(task, k, v)

    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    return task

def delete_task(db: Session, task: models.Task):
    db.delete(task)
    db.commit()

def task_to_out(task: models.Task) -> schemas.TaskOut:
    return schemas.TaskOut(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        tags=_text_to_tags(task.tags),
        due_at=task.due_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )