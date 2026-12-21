import csv
import gc
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from PIL import Image

KAOMOJI_TAGS = {
    "0_0", "(o)_(o)", "+_+", "+_-", "._.", "<o>_<o>", "<|>_<|>", "=_=", ">_<",
    "3_3", "6_9", ">_o", "@_@", "^_^", "o_o", "u_u", "x_x", "|_|", "||_||",
}

AVAILABLE_MODELS = [
    "SmilingWolf/wd-swinv2-tagger-v3",
    "SmilingWolf/wd-eva02-large-tagger-v3",
    "SmilingWolf/wd-vit-tagger-v3",
]


class WD14Tagger:
    def __init__(self) -> None:
        self.current_repo: str = ""
        self.current_use_cpu: bool = True
        self.session: ort.InferenceSession | None = None
        self.input_name: str = ""
        self.input_size: int = 448
        self.tag_names: List[str] = []
        self.general_indexes: List[int] = []
        self.character_indexes: List[int] = []

    def load_model(self, repo_id: str, use_cpu: bool = True) -> None:
        if (
            self.session is not None
            and self.current_repo == repo_id
            and self.current_use_cpu == use_cpu
        ):
            return

        self.unload_model()

        model_path = hf_hub_download(repo_id=repo_id, filename="model.onnx")
        csv_path = hf_hub_download(repo_id=repo_id, filename="selected_tags.csv")

        self._load_tags_csv(Path(csv_path))

        providers = ["CPUExecutionProvider"]
        if not use_cpu:
            available = ort.get_available_providers()
            if "CUDAExecutionProvider" in available:
                providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]

        self.session = ort.InferenceSession(model_path, providers=providers)
        input_meta = self.session.get_inputs()[0]
        self.input_name = input_meta.name
        self.input_size = int(input_meta.shape[1])
        self.current_repo = repo_id
        self.current_use_cpu = use_cpu

    def unload_model(self) -> None:
        if self.session is not None:
            del self.session
            self.session = None
            gc.collect()

    def _load_tags_csv(self, csv_path: Path) -> None:
        self.tag_names = []
        self.general_indexes = []
        self.character_indexes = []

        with csv_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                raw_name = row["name"].strip()
                formatted = (
                    raw_name if raw_name in KAOMOJI_TAGS else raw_name.replace("_", " ")
                )
                self.tag_names.append(formatted)
                category = int(row["category"])
                if category == 0:
                    self.general_indexes.append(idx)
                elif category == 4:
                    self.character_indexes.append(idx)

    def _preprocess(self, image_path: Path) -> np.ndarray:
        with Image.open(image_path) as img:
            # 透過画像は白背景に合成
            if img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            ):
                rgba = img.convert("RGBA")
                canvas = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                canvas.alpha_composite(rgba)
                rgb = canvas.convert("RGB")
            else:
                rgb = img.convert("RGB")

            # アスペクト比を維持したまま正方形に白パディング
            w, h = rgb.size
            max_dim = max(w, h)
            padded = Image.new("RGB", (max_dim, max_dim), (255, 255, 255))
            padded.paste(rgb, ((max_dim - w) // 2, (max_dim - h) // 2))

            resized = padded.resize(
                (self.input_size, self.input_size), Image.Resampling.BICUBIC
            )
            arr = np.asarray(resized, dtype=np.float32)
            # RGB -> BGR 変換（値域は 0.0 - 255.0 のまま）
            arr = arr[:, :, ::-1]
            return np.expand_dims(arr, axis=0)

    def predict(
        self,
        image_path: Path,
        general_threshold: float = 0.35,
        character_threshold: float = 0.85,
    ) -> Tuple[List[str], List[str]]:
        """
        戻り値: (general_tags, character_tags)
        """
        if self.session is None:
            raise RuntimeError("Model is not loaded.")

        input_tensor = self._preprocess(image_path)
        probs = self.session.run(None, {self.input_name: input_tensor})[0][0]

        general_pairs: List[Tuple[str, float]] = [
            (self.tag_names[i], float(probs[i]))
            for i in self.general_indexes
            if probs[i] >= general_threshold
        ]
        general_pairs.sort(key=lambda x: x[1], reverse=True)

        char_pairs: List[Tuple[str, float]] = [
            (self.tag_names[i], float(probs[i]))
            for i in self.character_indexes
            if probs[i] >= character_threshold
        ]
        char_pairs.sort(key=lambda x: x[1], reverse=True)

        return [t for t, _ in general_pairs], [t for t, _ in char_pairs]