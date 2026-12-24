"""Head pose utilities; solvePnP is optional and kept separate from the API."""
import math

def head_pose_from_euler(pitch: float, yaw: float, roll: float) -> dict:
    return {"pitch": float(pitch), "yaw": float(yaw), "roll": float(roll),
            "posture_deviation": min(1.0, (abs(pitch) / 45 + abs(yaw) / 60 + abs(roll) / 45) / 3)}

def solve_head_pose(image_points, image_size):
    """Estimate pitch/yaw/roll with OpenCV solvePnP if OpenCV is installed."""
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Install opencv-python and numpy for solvePnP head pose") from exc
    model = np.array([(0,0,0),(0,-330,-65),(-225,170,-135),(225,170,-135),(-150,-150,-125),(150,-150,-125)], dtype=float)
    image = np.asarray(image_points, dtype=float)
    if image.shape != (6, 2):
        raise ValueError("Expected six 2D face anchor points")
    width, height = image_size
    camera = np.array([[width,0,width/2],[0,width,height/2],[0,0,1]], dtype=float)
    ok, rotation, _ = cv2.solvePnP(model, image, camera, np.zeros((4,1)), flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        raise ValueError("Head pose solvePnP did not converge")
    matrix, _ = cv2.Rodrigues(rotation)
    angles = cv2.decomposeProjectionMatrix(np.hstack((matrix, np.zeros((3,1)))))[-1].flatten()
    return head_pose_from_euler(*angles)
