import launch

REQUIRED_PACKAGES = [
    ("onnxruntime", "onnxruntime"),
    ("huggingface_hub", "huggingface_hub"),
]

for module_name, package_name in REQUIRED_PACKAGES:
    if not launch.is_installed(module_name):
        launch.run_pip(
            f"install {package_name}",
            f"sd-webui-lora-captioner requirement: {package_name}",
        )