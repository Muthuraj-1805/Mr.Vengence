from fastapi import Request


def get_dependencies(request: Request):
    return request.app.state.engine, request.app.state.redis

