tasks = []
next_task_id = 1


def reset_storage():
    global next_task_id
    tasks.clear()
    next_task_id = 1


def create_task(data: dict, owner_id: int) -> dict:
    global next_task_id
    task = {"id": next_task_id, **data, "owner_id": owner_id}
    tasks.append(task)
    next_task_id += 1
    return task

