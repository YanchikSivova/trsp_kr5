from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.dependencies import get_current_user, get_storage
from app.schemas import TaskCreate, TaskRead, TaskStatusUpdate
from app.storage import create_task

router = APIRouter(prefix="/tasks", tags=["tasks"])
ALLOWED_STATUSES = {"todo", "in_progress", "done"}


def find_task(tasks: list[dict], task_id: int, owner_id: int) -> dict | None:
    return next((task for task in tasks if task["id"] == task_id and task["owner_id"] == owner_id), None)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task_route(payload: TaskCreate, user: dict = Depends(get_current_user)):
    return create_task(payload.model_dump(), user["id"])


@router.get("", response_model=list[TaskRead])
def list_tasks(
    status: str | None = None,
    min_priority: int | None = None,
    user: dict = Depends(get_current_user),
    tasks: list[dict] = Depends(get_storage),
):
    if status is not None and status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    if min_priority is not None and not 1 <= min_priority <= 5:
        raise HTTPException(status_code=400, detail="Invalid min_priority filter")

    result = [task for task in tasks if task["owner_id"] == user["id"]]
    if status is not None:
        result = [task for task in result if task["status"] == status]
    if min_priority is not None:
        result = [task for task in result if task["priority"] >= min_priority]
    return result


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, user: dict = Depends(get_current_user), tasks: list[dict] = Depends(get_storage)):
    task = find_task(tasks, task_id, user["id"])
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.patch("/{task_id}/status", response_model=TaskRead)
def update_status(
    task_id: int,
    payload: TaskStatusUpdate,
    user: dict = Depends(get_current_user),
    tasks: list[dict] = Depends(get_storage),
):
    task = find_task(tasks, task_id, user["id"])
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task["status"] = payload.status
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, user: dict = Depends(get_current_user), tasks: list[dict] = Depends(get_storage)):
    task = find_task(tasks, task_id, user["id"])
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    tasks.remove(task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
