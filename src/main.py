from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from .db import SessionLocal, engine
from . import models, schemas, crud, ai

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Intelligent Task Manager (AI/LLM Track)")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/health")
def health():
    return {"ok": True}

# ---------- CRUD ----------
@app.post("/tasks", response_model=schemas.TaskOut)
def create_task(task_in: schemas.TaskCreate, db: Session = Depends(get_db)):
    task = crud.create_task(db, task_in)
    return crud.task_to_out(task)

@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return crud.task_to_out(task)

@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    tasks = crud.list_tasks(db, skip=skip, limit=limit)
    return [crud.task_to_out(t) for t in tasks]

@app.patch("/tasks/{task_id}", response_model=schemas.TaskOut)
def patch_task(task_id: int, patch: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task = crud.update_task(db, task, patch)
    return crud.task_to_out(task)

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    crud.delete_task(db, task)
    return {"deleted": True}

# ---------- AI / LLM ----------
@app.post("/tasks/nl", response_model=schemas.TaskOut)
def create_task_from_nl(payload: schemas.NLTaskIn, db: Session = Depends(get_db)):
    data = ai.parse_task_from_text(payload.text)

    
    due_at = data.get("due_at", None)
    if isinstance(due_at, str):
        try:
            from datetime import datetime
            due_at = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
        except Exception:
            due_at = None

    task_in = schemas.TaskCreate(
        title=data.get("title") or payload.text[:80],
        description=data.get("description"),
        status=data.get("status") or "pending",
        priority=data.get("priority") or "medium",
        tags=data.get("tags") or [],
        due_at=due_at,
    )
    task = crud.create_task(db, task_in)
    return crud.task_to_out(task)

@app.post("/tasks/{task_id}/breakdown")
def breakdown(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    subtasks = ai.breakdown_task(task.title, task.description)
    return {"task_id": task_id, "subtasks": subtasks}

@app.get("/tasks/summary")
def summary(db: Session = Depends(get_db)):
    tasks = crud.list_tasks(db, skip=0, limit=1000)
    tasks_out = [crud.task_to_out(t).dict() for t in tasks]
    text = ai.summarize_tasks(tasks_out)
    return {"summary": text}

@app.get("/tasks/smart_search")
def smart_search(query: str, k: int = 5, db: Session = Depends(get_db)):
    tasks = crud.list_tasks(db, skip=0, limit=1000)
    tasks_out = [crud.task_to_out(t).dict() for t in tasks]

    ids = ai.smart_search_tasks(query=query, tasks=tasks_out, k=k)

    
    id_set = set(ids)
    ordered = [t for tid in ids for t in tasks_out if t["id"] == tid]
    return {"query": query, "task_ids": ids, "tasks": ordered}


@app.get("/tasks/{task_id}/similar")
def similar(task_id: int, k: int = 5, db: Session = Depends(get_db)):
    tasks = crud.list_tasks(db, skip=0, limit=1000)
    tasks_out = [crud.task_to_out(t).dict() for t in tasks]

    ids = ai.similar_tasks(task_id=task_id, tasks=tasks_out, k=k)
    ordered = [t for tid in ids for t in tasks_out if t["id"] == tid]
    return {"task_id": task_id, "similar_task_ids": ids, "tasks": ordered}