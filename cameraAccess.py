"""Standalone webcam capture test (needs: pip install opencv-python)."""
import os

import cv2


def main():
    cap = cv2.VideoCapture(0)  # 0 is usually the default webcam
    if not cap.isOpened():
        print("Error: Could not access the camera.")
        return
    try:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            return
        cv2.imshow("Captured Image", frame)
        os.makedirs("captured_images", exist_ok=True)
        filename = os.path.join("captured_images", "captured_image.jpg")
        cv2.imwrite(filename, frame)
        print(f"Image saved to {filename}")
        cv2.waitKey(0)
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
