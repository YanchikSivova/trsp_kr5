from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.dependencies import get_current_user_id
from app.schemas import TaskCreate, TaskRead, TaskStatusUpdate
from app.storage import create_task, get_task_for_owner, tasks

router = APIRouter(prefix="/tasks", tags=["tasks"])
ALLOWED_STATUSES = {"todo", "in_progress", "done"}


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task_route(payload: TaskCreate, user_id: int = Depends(get_current_user_id)):
    return create_task(payload.model_dump(), user_id)


@router.get("", response_model=list[TaskRead])
def list_tasks(
    status: str | None = None,
    min_priority: int | None = None,
    user_id: int = Depends(get_current_user_id),
):
    if status is not None and status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    if min_priority is not None and not 1 <= min_priority <= 5:
        raise HTTPException(status_code=400, detail="Invalid min_priority filter")

    result = [task for task in tasks if task["owner_id"] == user_id]
    if status is not None:
        result = [task for task in result if task["status"] == status]
    if min_priority is not None:
        result = [task for task in result if task["priority"] >= min_priority]
    return result


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, user_id: int = Depends(get_current_user_id)):
    task = get_task_for_owner(task_id, user_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.patch("/{task_id}/status", response_model=TaskRead)
def update_task_status(task_id: int, payload: TaskStatusUpdate, user_id: int = Depends(get_current_user_id)):
    task = get_task_for_owner(task_id, user_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task["status"] = payload.status
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, user_id: int = Depends(get_current_user_id)):
    task = get_task_for_owner(task_id, user_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    tasks.remove(task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
