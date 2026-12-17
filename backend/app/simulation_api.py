
from threading import Lock

from fastapi import APIRouter, HTTPException

from .sumo_controller import SUMOController

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])

_controller = None
_lock = Lock()


@router.post("/start")
def start_simulation():
    global _controller

    with _lock:
        if _controller is not None:
            raise HTTPException(
                status_code=409,
                detail="Simulation is already running."
            )

        controller = SUMOController()

        try:
            snapshot = controller.start()
            _controller = controller

            return {
                "status": "running",
                "message": "SUMO simulation started.",
                "data": snapshot,
            }
        except Exception as exc:
            controller.close()
            raise HTTPException(status_code=500, detail=str(exc))


@router.post("/step")
def advance_simulation():
    with _lock:
        if _controller is None:
            raise HTTPException(
                status_code=409,
                detail="Start the simulation first."
            )

        try:
            return _controller.step()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))


@router.get("/status")
def simulation_status():
    with _lock:
        if _controller is None:
            return {
                "status": "stopped",
                "message": "No active SUMO simulation."
            }

        return {
            "status": "running",
            "data": _controller.get_snapshot(),
        }


@router.post("/stop")
def stop_simulation():
    global _controller

    with _lock:
        if _controller is None:
            return {
                "status": "stopped",
                "message": "Simulation is already stopped."
            }

        try:
            _controller.close()
        finally:
            _controller = None

        return {
            "status": "stopped",
            "message": "SUMO simulation stopped successfully.",
        }


import asyncio
from fastapi import WebSocket, WebSocketDisconnect


@router.websocket("/ws/live")
async def live_simulation_stream(websocket: WebSocket):
    global _controller

    await websocket.accept()

    with _lock:
        if _controller is None:
            await websocket.send_json({
                "type": "error",
                "message": "Start the SUMO simulation before connecting."
            })
            await websocket.close(code=1008)
            return

    try:
        while True:
            with _lock:
                if _controller is None:
                    snapshot = None
                    error = None
                else:
                    try:
                        snapshot = _controller.step()
                        error = None
                    except Exception as exc:
                        error = str(exc)
                        try:
                            _controller.close()
                        finally:
                            _controller = None
                        snapshot = None

            if snapshot is None:
                if error:
                    await websocket.send_json({
                        "type": "simulation_error",
                        "message": error
                    })
                else:
                    await websocket.send_json({
                        "type": "simulation_stopped",
                        "message": "Simulation has stopped."
                    })
                break

            await websocket.send_json({
                "type": "simulation_update",
                "data": snapshot
            })

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass
    finally:
        if websocket.client_state.name == "CONNECTED":
            await websocket.close()
