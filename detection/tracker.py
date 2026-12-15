from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from detection.detector import Detection


def _iou(first: Tuple[int, int, int, int], second: Tuple[int, int, int, int]) -> float:
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0, right - left) * max(0, bottom - top)
    first_area = max(0, first[2] - first[0]) * max(0, first[3] - first[1])
    second_area = max(0, second[2] - second[0]) * max(0, second[3] - second[1])
    union = first_area + second_area - intersection
    return intersection / union if union else 0.0


@dataclass
class Track:
    track_id: int
    box: Tuple[int, int, int, int]
    category: str
    missed_frames: int = 0


class VehicleTracker:
    """Lightweight IoU tracker that retains IDs through short detection gaps."""

    def __init__(self, iou_threshold: float = 0.25, max_missed_frames: int = 12):
        self.iou_threshold = iou_threshold
        self.max_missed_frames = max_missed_frames
        self.next_id = 1
        self.tracks: Dict[int, Track] = {}
        self.seen_ids: Set[int] = set()

    def update(self, detections: List[Detection]) -> List[Detection]:
        candidates = []
        for track_id, track in self.tracks.items():
            for index, detection in enumerate(detections):
                if track.category == detection.category:
                    overlap = _iou(track.box, detection.box)
                    if overlap >= self.iou_threshold:
                        candidates.append((overlap, track_id, index))
        candidates.sort(reverse=True)

        matched_tracks = set()
        matched_detections = set()
        for _, track_id, index in candidates:
            if track_id in matched_tracks or index in matched_detections:
                continue
            detection = detections[index]
            self.tracks[track_id] = Track(track_id, detection.box, detection.category)
            detection.track_id = track_id
            matched_tracks.add(track_id)
            matched_detections.add(index)

        for index, detection in enumerate(detections):
            if index in matched_detections:
                continue
            track_id = self.next_id
            self.next_id += 1
            self.tracks[track_id] = Track(track_id, detection.box, detection.category)
            detection.track_id = track_id
            self.seen_ids.add(track_id)

        for track_id in list(self.tracks):
            if track_id not in matched_tracks and self.tracks[track_id].missed_frames == 0:
                if track_id not in {d.track_id for d in detections}:
                    self.tracks[track_id].missed_frames += 1
            elif track_id not in matched_tracks and self.tracks[track_id].missed_frames > 0:
                self.tracks[track_id].missed_frames += 1
            if self.tracks[track_id].missed_frames > self.max_missed_frames:
                del self.tracks[track_id]

        return detections
