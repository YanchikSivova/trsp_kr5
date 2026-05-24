from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.dependencies import get_storage, require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def stats(_: dict = Depends(require_admin), tasks: list[dict] = Depends(get_storage)):
    by_status = {"todo": 0, "in_progress": 0, "done": 0}
    for task in tasks:
        by_status[task["status"]] += 1
    return {"total_tasks": len(tasks), "by_status": by_status}


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_any_task(task_id: int, _: dict = Depends(require_admin), tasks: list[dict] = Depends(get_storage)):
    task = next((item for item in tasks if item["id"] == task_id), None)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    tasks.remove(task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
