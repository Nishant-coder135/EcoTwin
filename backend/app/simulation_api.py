import asyncio
from threading import Lock

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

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
                "message": "PPO-controlled SUMO simulation started.",
                "data": snapshot,
            }

        except Exception as exc:
            controller.close()
            raise HTTPException(
                status_code=500,
                detail=str(exc)
            )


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
            raise HTTPException(
                status_code=500,
                detail=str(exc)
            )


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
            "message": "PPO-controlled simulation stopped successfully.",
        }


@router.websocket("/ws/live")
async def live_simulation_stream(websocket: WebSocket):
    global _controller

    await websocket.accept()

    with _lock:
        if _controller is None:
            await websocket.send_json({
                "type": "error",
                "message": "Start the simulation before connecting."
            })
            await websocket.close(code=1008)
            return

    try:
        while True:
            with _lock:
                if _controller is None:
                    snapshot = None
                    error = None
                    finished = False
                else:
                    try:
                        snapshot = _controller.step()
                        error = None
                        finished = snapshot["finished"]

                        if finished:
                            _controller.close()
                            _controller = None

                    except Exception as exc:
                        error = str(exc)

                        try:
                            _controller.close()
                        finally:
                            _controller = None

                        snapshot = None
                        finished = False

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

            if finished:
                await websocket.send_json({
                    "type": "simulation_stopped",
                    "message": "The 600-second PPO simulation has completed."
                })
                break

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass

    finally:
        if websocket.client_state.name == "CONNECTED":
            await websocket.close()