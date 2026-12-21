import copy
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import gradio as gr
from modules import script_callbacks

# 拡張機能ルートを sys.path に追加
EXT_ROOT = Path(__file__).resolve().parent.parent
if str(EXT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXT_ROOT))

from captioner_core.tag_filter import build_initial_captions
from captioner_core.tagger import AVAILABLE_MODELS, WD14Tagger

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

MODE_STD = "標準（全タグ）"
MODE_CHAR = "人物 LoRA 用（人物特徴を除外）"
MODE_CLOTH = "服装 LoRA 用（服装特徴を除外）"
OUTPUT_MODES = [MODE_STD, MODE_CHAR, MODE_CLOTH]

TARGET_KEY_MAP = {
    MODE_STD: "std",
    MODE_CHAR: "char",
    MODE_CLOTH: "cloth",
}

MAX_UNDO_HISTORY = 10

# シングルトンとしてタガーを保持
TAGGER = WD14Tagger()


def _sanitize_path(raw_path: str) -> Path:
    cleaned = raw_path.strip().strip('"').strip("'")
    return Path(cleaned)


def _split_tags(caption: str) -> List[str]:
    return [t.strip() for t in caption.split(",") if t.strip()]


def _dedupe_preserve_order(tags: List[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for tag in tags:
        key = tag.lower()
        if key not in seen:
            seen.add(key)
            result.append(tag)
    return result


def _format_with_trigger(trigger: str, caption: str) -> str:
    trig = trigger.strip().strip(",")
    cap = caption.strip().strip(",")
    if trig and cap:
        return f"{trig}, {cap}"
    return trig or cap


def _commit_current_edits(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
) -> Dict[str, Any]:
    items = state.get("items", [])
    idx = state.get("current_index", 0)
    if items and 0 <= idx < len(items):
        items[idx]["std"] = std_text
        items[idx]["char"] = char_text
        items[idx]["cloth"] = cloth_text
    return state


def _push_undo_snapshot(state: Dict[str, Any]) -> None:
    undo_stack = state.setdefault("undo_stack", [])
    undo_stack.append(copy.deepcopy(state.get("items", [])))
    if len(undo_stack) > MAX_UNDO_HISTORY:
        del undo_stack[0]


def _get_view_outputs(state: Dict[str, Any]) -> Tuple[str, str | None, str, str, str]:
    items = state.get("items", [])
    idx = state.get("current_index", 0)
    if not items or not (0 <= idx < len(items)):
        return "画像が読み込まれていません", None, "", "", ""

    item = items[idx]
    header = f"[{idx + 1} / {len(items)}] {item['name']}"
    return header, item["path"], item["std"], item["char"], item["cloth"]


def analyze_folder(
    folder_path_str: str,
    model_repo: str,
    general_threshold: float,
    use_cpu: bool,
    unload_after: bool,
    progress=gr.Progress(),
):
    folder = _sanitize_path(folder_path_str)
    if not folder.exists() or not folder.is_dir():
        empty_state = {"items": [], "current_index": 0, "undo_stack": []}
        return (
            empty_state,
            [],
            "エラー: 指定されたフォルダが存在しません。",
            None,
            "",
            "",
            "",
            "フォルダパスを確認してください。",
        )

    image_files = sorted(
        [
            p
            for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        ],
        key=lambda p: p.name.lower(),
    )

    if not image_files:
        empty_state = {"items": [], "current_index": 0, "undo_stack": []}
        return (
            empty_state,
            [],
            "エラー: 対象フォルダに画像が見つかりません。",
            None,
            "",
            "",
            "",
            "対応形式: PNG, JPG, JPEG, WEBP, BMP",
        )

    progress(0.0, desc="WD14 モデルを読み込み中...")
    TAGGER.load_model(model_repo, use_cpu=use_cpu)

    items: List[Dict[str, str]] = []
    gallery_data: List[Tuple[str, str]] = []

    total = len(image_files)
    for i, img_path in enumerate(image_files):
        progress((i + 1) / total, desc=f"解析中 ({i + 1}/{total}): {img_path.name}")
        gen_tags, char_tags = TAGGER.predict(
            img_path, general_threshold=general_threshold
        )
        std_cap, char_cap, cloth_cap = build_initial_captions(gen_tags, char_tags)
        items.append(
            {
                "path": str(img_path),
                "name": img_path.name,
                "std": std_cap,
                "char": char_cap,
                "cloth": cloth_cap,
            }
        )
        gallery_data.append((str(img_path), img_path.name))

    if unload_after:
        TAGGER.unload_model()

    new_state = {"items": items, "current_index": 0, "undo_stack": []}
    header, preview_path, std_t, char_t, cloth_t = _get_view_outputs(new_state)
    status = f"解析完了: {total} 枚の画像を読み込みました。"
    return new_state, gallery_data, header, preview_path, std_t, char_t, cloth_t, status


def select_from_gallery(
    evt: gr.SelectData,
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    if state.get("items"):
        state["current_index"] = int(evt.index)
    header, preview_path, std_t, char_t, cloth_t = _get_view_outputs(state)
    return state, header, preview_path, std_t, char_t, cloth_t


def move_index(
    delta: int,
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    items = state.get("items", [])
    if items:
        cur = state.get("current_index", 0)
        state["current_index"] = max(0, min(len(items) - 1, cur + delta))
    header, preview_path, std_t, char_t, cloth_t = _get_view_outputs(state)
    return state, header, preview_path, std_t, char_t, cloth_t


def batch_delete_tags(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
    delete_input: str,
    target_modes: List[str],
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    items = state.get("items", [])
    if not items:
        return state, std_text, char_text, cloth_text, "対象の画像が読み込まれていません。"

    delete_targets = {t.lower() for t in _split_tags(delete_input)}
    if not delete_targets:
        return state, std_text, char_text, cloth_text, "削除するタグを入力してください。"

    target_keys = [TARGET_KEY_MAP[m] for m in target_modes if m in TARGET_KEY_MAP]
    if not target_keys:
        return state, std_text, char_text, cloth_text, "適用対象を 1 つ以上選択してください。"

    _push_undo_snapshot(state)

    affected_images = 0
    removed_count = 0

    for item in items:
        image_changed = False
        for key in target_keys:
            tags = _split_tags(item[key])
            new_tags = [t for t in tags if t.lower() not in delete_targets]
            diff = len(tags) - len(new_tags)
            if diff > 0:
                item[key] = ", ".join(new_tags)
                removed_count += diff
                image_changed = True
        if image_changed:
            affected_images += 1

    if removed_count == 0:
        # 変更がなければ Undo 履歴を戻す
        state["undo_stack"].pop()
        status = "指定されたタグに一致する項目は見つかりませんでした。"
    else:
        status = (
            f"一括削除完了: {affected_images} 枚の画像から計 {removed_count} 件のタグを削除しました。"
        )

    _, _, std_t, char_t, cloth_t = _get_view_outputs(state)
    return state, std_t, char_t, cloth_t, status


def batch_replace_tag(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
    find_input: str,
    replace_input: str,
    target_modes: List[str],
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    items = state.get("items", [])
    if not items:
        return state, std_text, char_text, cloth_text, "対象の画像が読み込まれていません。"

    find_tag = find_input.strip().strip(",").lower()
    if not find_tag:
        return state, std_text, char_text, cloth_text, "置換前のタグを入力してください。"

    replacement_tags = _split_tags(replace_input)
    if not replacement_tags:
        return (
            state,
            std_text,
            char_text,
            cloth_text,
            "置換後のタグが空です。タグを消す場合は「一括削除」を使用してください。",
        )

    target_keys = [TARGET_KEY_MAP[m] for m in target_modes if m in TARGET_KEY_MAP]
    if not target_keys:
        return state, std_text, char_text, cloth_text, "適用対象を 1 つ以上選択してください。"

    _push_undo_snapshot(state)

    affected_images = 0
    replaced_count = 0

    for item in items:
        image_changed = False
        for key in target_keys:
            tags = _split_tags(item[key])
            new_tags: List[str] = []
            field_changed = False
            for t in tags:
                if t.lower() == find_tag:
                    new_tags.extend(replacement_tags)
                    replaced_count += 1
                    field_changed = True
                else:
                    new_tags.append(t)
            if field_changed:
                item[key] = ", ".join(_dedupe_preserve_order(new_tags))
                image_changed = True
        if image_changed:
            affected_images += 1

    if replaced_count == 0:
        state["undo_stack"].pop()
        status = f"タグ「{find_input.strip()}」は見つかりませんでした。"
    else:
        status = (
            f"一括置換完了: {affected_images} 枚の画像で計 {replaced_count} 件を置換しました。"
        )

    _, _, std_t, char_t, cloth_t = _get_view_outputs(state)
    return state, std_t, char_t, cloth_t, status


def undo_batch_edit(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
):
    undo_stack = state.get("undo_stack", [])
    if not undo_stack:
        return state, std_text, char_text, cloth_text, "元に戻せる一括操作の履歴がありません。"

    state["items"] = undo_stack.pop()
    _, _, std_t, char_t, cloth_t = _get_view_outputs(state)
    return state, std_t, char_t, cloth_t, "直前の一括操作を元に戻しました。"


def _write_item_file(
    item: Dict[str, str],
    output_mode: str,
    trigger_word: str,
) -> str:
    img_path = Path(item["path"])

    if output_mode == MODE_CHAR:
        raw_text = item["char"]
    elif output_mode == MODE_CLOTH:
        raw_text = item["cloth"]
    else:
        raw_text = item["std"]

    content = _format_with_trigger(trigger_word, raw_text)
    out_path = img_path.with_suffix(".txt")
    out_path.write_text(content, encoding="utf-8")
    return out_path.name


def save_current_image(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
    output_mode: str,
    trigger_word: str,
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    items = state.get("items", [])
    idx = state.get("current_index", 0)
    if not items or not (0 <= idx < len(items)):
        return state, "保存対象の画像がありません。"

    item = items[idx]
    out_name = _write_item_file(item, output_mode, trigger_word)
    return state, f"保存完了: {out_name}（モード: {output_mode}）"


def save_all_images(
    state: Dict[str, Any],
    std_text: str,
    char_text: str,
    cloth_text: str,
    output_mode: str,
    trigger_word: str,
):
    state = _commit_current_edits(state, std_text, char_text, cloth_text)
    items = state.get("items", [])
    if not items:
        return state, "保存対象の画像がありません。"

    for item in items:
        _write_item_file(item, output_mode, trigger_word)

    return (
        state,
        f"一括保存完了: {len(items)} 枚の同名 .txt を出力しました（モード: {output_mode}）。",
    )


def on_ui_tabs():
    with gr.Blocks(analytics_enabled=False) as ui_component:
        state = gr.State({"items": [], "current_index": 0, "undo_stack": []})

        with gr.Row():
            folder_input = gr.Textbox(
                label="画像フォルダパス（ローカル）",
                placeholder=r"例: D:\Datasets\my_lora_images",
                scale=4,
            )
            analyze_btn = gr.Button("フォルダを読み込んで解析", variant="primary", scale=1)

        with gr.Row():
            model_dropdown = gr.Dropdown(
                label="WD14 Tagger モデル",
                choices=AVAILABLE_MODELS,
                value=AVAILABLE_MODELS[0],
                scale=2,
            )
            threshold_slider = gr.Slider(
                label="General しきい値",
                minimum=0.1,
                maximum=0.9,
                step=0.05,
                value=0.35,
                scale=2,
            )
            use_cpu_chk = gr.Checkbox(label="CPU 推論を使用（VRAM節約）", value=True)
            unload_chk = gr.Checkbox(label="解析後にモデルをメモリ解放", value=True)

        gr.Markdown("---")

        with gr.Row():
            output_mode_radio = gr.Radio(
                label="保存するキャプション種別（排他選択・すべて画像と同名の .txt として保存）",
                choices=OUTPUT_MODES,
                value=MODE_CHAR,
                scale=3,
            )
            trigger_input = gr.Textbox(
                label="トリガーワード（先頭に自動挿入・不要なら空欄）",
                placeholder="例: ohwx woman",
                scale=2,
            )
            save_all_btn = gr.Button("全画像を一括保存", variant="primary", scale=1)

        with gr.Accordion("一括編集（全画像からのタグ一括削除・一括置換）", open=False):
            batch_target_chk = gr.CheckboxGroup(
                label="適用対象のキャプション欄",
                choices=OUTPUT_MODES,
                value=OUTPUT_MODES,
            )
            with gr.Row():
                delete_tags_input = gr.Textbox(
                    label="一括削除するタグ（カンマ区切りで複数指定可・完全一致）",
                    placeholder="例: watermark, signature, blurry",
                    scale=4,
                )
                batch_delete_btn = gr.Button("全画像から一括削除", scale=1)

            with gr.Row():
                replace_find_input = gr.Textbox(
                    label="置換前のタグ（1 タグ指定・完全一致）",
                    placeholder="例: school uniform",
                    scale=2,
                )
                replace_with_input = gr.Textbox(
                    label="置換後のタグ（カンマ区切りで複数展開も可）",
                    placeholder="例: blazer, pleated skirt",
                    scale=2,
                )
                batch_replace_btn = gr.Button("全画像で一括置換", scale=1)

            undo_batch_btn = gr.Button("直前の一括操作を元に戻す（Undo）")

        status_box = gr.Textbox(label="ステータス", interactive=False)

        gr.Markdown("---")

        with gr.Row():
            with gr.Column(scale=2):
                gallery = gr.Gallery(
                    label="読み込み済み画像一覧（クリックで選択）",
                    columns=4,
                    height=520,
                    object_fit="contain",
                )
                with gr.Row():
                    prev_btn = gr.Button("← 前の画像")
                    next_btn = gr.Button("次の画像 →")

            with gr.Column(scale=3):
                current_header = gr.Markdown("画像が読み込まれていません")
                preview_image = gr.Image(
                    label="選択中の画像",
                    type="filepath",
                    height=260,
                    interactive=False,
                )
                std_box = gr.Textbox(
                    label="標準（全タグ）",
                    lines=3,
                    interactive=True,
                )
                char_box = gr.Textbox(
                    label="人物 LoRA 用（人物特徴を除外）",
                    lines=3,
                    interactive=True,
                )
                cloth_box = gr.Textbox(
                    label="服装 LoRA 用（服装特徴を除外）",
                    lines=3,
                    interactive=True,
                )
                save_one_btn = gr.Button("この画像だけ保存")

        # イベント接続
        analyze_btn.click(
            fn=analyze_folder,
            inputs=[
                folder_input,
                model_dropdown,
                threshold_slider,
                use_cpu_chk,
                unload_chk,
            ],
            outputs=[
                state,
                gallery,
                current_header,
                preview_image,
                std_box,
                char_box,
                cloth_box,
                status_box,
            ],
        )

        gallery.select(
            fn=select_from_gallery,
            inputs=[state, std_box, char_box, cloth_box],
            outputs=[state, current_header, preview_image, std_box, char_box, cloth_box],
        )

        prev_btn.click(
            fn=lambda st, s, c, cl: move_index(-1, st, s, c, cl),
            inputs=[state, std_box, char_box, cloth_box],
            outputs=[state, current_header, preview_image, std_box, char_box, cloth_box],
        )

        next_btn.click(
            fn=lambda st, s, c, cl: move_index(1, st, s, c, cl),
            inputs=[state, std_box, char_box, cloth_box],
            outputs=[state, current_header, preview_image, std_box, char_box, cloth_box],
        )

        batch_delete_btn.click(
            fn=batch_delete_tags,
            inputs=[
                state,
                std_box,
                char_box,
                cloth_box,
                delete_tags_input,
                batch_target_chk,
            ],
            outputs=[state, std_box, char_box, cloth_box, status_box],
        )

        batch_replace_btn.click(
            fn=batch_replace_tag,
            inputs=[
                state,
                std_box,
                char_box,
                cloth_box,
                replace_find_input,
                replace_with_input,
                batch_target_chk,
            ],
            outputs=[state, std_box, char_box, cloth_box, status_box],
        )

        undo_batch_btn.click(
            fn=undo_batch_edit,
            inputs=[state, std_box, char_box, cloth_box],
            outputs=[state, std_box, char_box, cloth_box, status_box],
        )

        save_one_btn.click(
            fn=save_current_image,
            inputs=[
                state,
                std_box,
                char_box,
                cloth_box,
                output_mode_radio,
                trigger_input,
            ],
            outputs=[state, status_box],
        )

        save_all_btn.click(
            fn=save_all_images,
            inputs=[
                state,
                std_box,
                char_box,
                cloth_box,
                output_mode_radio,
                trigger_input,
            ],
            outputs=[state, status_box],
        )

    return [(ui_component, "LoRA Captioner", "lora_captioner_tab")]


script_callbacks.on_ui_tabs(on_ui_tabs)