import cv2
import numpy as np
from deep_sort_realtime.deepsort_tracker import DeepSort
import os

# 修复OpenMP冲突
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'


class DeepSortTracker:
    def __init__(self, model_path='yolov8n.pt', max_age=30, min_conf=0.5):
        """
        初始化DeepSort追踪器
        :param model_path: YOLOv8模型路径
        :param max_age: 目标最大保留帧数(默认30)
        :param min_conf: 最小检测置信度(默认0.5)
        """
        from ultralytics import YOLO
        self.model = YOLO(model_path)
        self.tracker = DeepSort(
            max_age=max_age,
            n_init=3,  # 需要连续3帧检测到才确认新目标
            nn_budget=100,  # 特征存储预算
            max_iou_distance=0.7,  # 最大IOU距离
            max_cosine_distance=0.3  # 最大余弦距离
        )
        self.track_history = {}  # 跟踪历史 {id: [positions]}
        self.disappeared = {}  # 消失帧数计数器 {id: count}
        self.max_age = max_age  # 最大允许消失帧数
        self.min_conf = min_conf  # 最小检测置信度
        self.selected_id = None  # 用户选定的追踪ID
        self.class_names = self.model.names  # 获取类别名称字典
        self.next_id = 0  # 下一个可用ID

    def update(self, frame):
        """处理视频帧并更新追踪状态"""
        # 使用YOLOv8进行目标检测
        results = self.model(frame, conf=self.min_conf)  # 应用置信度阈值

        # 准备DeepSort输入格式
        detections = []
        for result in results:
            boxes = result.boxes.xyxy.cpu().numpy()
            confs = result.boxes.conf.cpu().numpy()
            clss = result.boxes.cls.cpu().numpy()

            for box, conf, cls in zip(boxes, confs, clss):
                if conf >= self.min_conf:  # 只保留高置信度检测
                    detections.append(([box[0], box[1], box[2] - box[0], box[3] - box[1]], conf, int(cls)))

        # 使用DeepSort进行目标追踪
        tracks = self.tracker.update_tracks(detections, frame=frame)

        # 更新追踪历史
        current_ids = set()
        for track in tracks:
            if not track.is_confirmed():
                continue

            track_id = track.track_id
            ltrb = track.to_ltrb()
            center = ((ltrb[0] + ltrb[2]) / 2, (ltrb[1] + ltrb[3]) / 2)

            # 初始化新目标
            if track_id not in self.track_history:
                self.track_history[track_id] = []
                self.disappeared[track_id] = 0

            # 更新目标状态
            self.track_history[track_id].append(center)
            self.disappeared[track_id] = 0  # 重置消失计数器
            current_ids.add(track_id)

            # 获取检测类别
            class_id = track.det_class if hasattr(track, 'det_class') else 0
            class_name = self.class_names.get(class_id, 'unknown')

            # 绘制检测框和ID+类别
            color = (0, 255, 0) if track_id == self.selected_id else (255, 0, 0)
            cv2.rectangle(frame,
                          (int(ltrb[0]), int(ltrb[1])),
                          (int(ltrb[2]), int(ltrb[3])),
                          color, 2)

            # 显示ID和类别信息
            info_text = f"{class_name} ID:{track_id}"
            cv2.putText(frame, info_text,
                        (int(ltrb[0]), int(ltrb[1]) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # 处理消失的目标
        all_ids = set(self.track_history.keys())
        missing_ids = all_ids - current_ids

        for track_id in missing_ids:
            self.disappeared[track_id] += 1

            # 如果目标消失时间过长，则移除该目标
            if self.disappeared[track_id] > self.max_age:
                self._remove_track(track_id)

        # 仅绘制当前存在的目标的轨迹
        if self.selected_id and self.selected_id in current_ids:
            if self.selected_id in self.track_history:
                points = np.array(self.track_history[self.selected_id], dtype=np.int32)
                if len(points) > 1:
                    cv2.polylines(frame, [points], False, (0, 255, 255), 2)

        return frame

    def _remove_track(self, track_id):
        """完全移除追踪目标及其历史记录"""
        if track_id in self.track_history:
            del self.track_history[track_id]
        if track_id in self.disappeared:
            del self.disappeared[track_id]
        if track_id == self.selected_id:
            self.selected_id = None

    def select_object(self, x, y):
        """通过坐标选择追踪目标"""
        for track_id, positions in self.track_history.items():
            if not positions:
                continue

            last_pos = positions[-1]
            # 简单判断点击位置是否在目标附近
            if abs(x - last_pos[0]) < 50 and abs(y - last_pos[1]) < 50:
                self.selected_id = track_id
                print(f"已选择追踪目标 ID: {self.selected_id}")
                return True
        return False


if __name__ == "__main__":

    tracker = DeepSortTracker(min_conf=0.6)  # 设置更高的最小置信度
    video_path = "4K Road traffic video for object detection and tracking - free download now!.mp4"
    cap = cv2.VideoCapture(video_path)  # 使用摄像头或替换为视频路径

    cv2.namedWindow("DeepSort Tracking")
    cv2.setMouseCallback("DeepSort Tracking", lambda event, x, y, flags, param:
    tracker.select_object(x, y) if event == cv2.EVENT_LBUTTONDOWN else None)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame = tracker.update(frame)
        cv2.imshow("DeepSort Tracking", frame)

        if cv2.waitKey(1) == 27:  # ESC键退出
            break

    cap.release()
    cv2.destroyAllWindows()
