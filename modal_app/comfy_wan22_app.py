import subprocess
from pathlib import Path

import modal
import os

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    load_dotenv = None

if load_dotenv is not None:
    load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS_FILE = PROJECT_ROOT / "requirements.txt"


def env_str(name: str, default: str) -> str:
    """Read a string value from the environment with a default fallback."""
    return os.getenv(name, default)


def env_int(name: str, default: int) -> int:
    """Read an integer value from the environment with a default fallback."""
    value = os.getenv(name)
    return int(value) if value is not None else default

# Shared Hugging Face cache volume so model downloads survive rebuilds and restarts.
VOLUME_NAME = env_str("WAN22_VOLUME_NAME", "hf-hub-cache")
APP_NAME = env_str("WAN22_APP_NAME", "comfyui-wan22")
GPU_TYPE = env_str("WAN22_GPU", "A100")
MAX_CONTAINERS = env_int("WAN22_MAX_CONTAINERS", 1)
MAX_INPUTS = env_int("WAN22_MAX_INPUTS", 10)
TIMEOUT_SECONDS = env_int("WAN22_TIMEOUT", 1800)
SCALEDOWN_WINDOW_SECONDS = env_int("WAN22_SCALEDOWN_WINDOW", 30)
WEB_PORT = env_int("WAN22_WEB_PORT", 8000)
WEB_STARTUP_TIMEOUT_SECONDS = env_int("WAN22_WEB_STARTUP_TIMEOUT", 60)
HF_SECRET_NAME = env_str("WAN22_HF_SECRET_NAME", "huggingface")

vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

# Base container image with ComfyUI and the custom nodes this workflow expects.
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "git",
        "nano",
        "libgl1-mesa-glx",
        "libglib2.0-0",
    )
    .pip_install_from_requirements(REQUIREMENTS_FILE)
    .run_commands(
        "comfy --skip-prompt install --fast-deps --nvidia --version 0.11.1"
    )
)

# Add optional custom nodes at image build time.
image = (
    image.run_commands(
        "comfy node install --fast-deps image-resize-comfyui"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/Comfy-Org/ComfyUI-Manager"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/ltdrdata/ComfyUI-Impact-Pack"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/ltdrdata/ComfyUI-Inspire-Pack"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/city96/ComfyUI-GGUF"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/chrisgoringe/cg-use-everywhere"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/Fannovel16/ComfyUI-Frame-Interpolation"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/M1kep/ComfyLiterals"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/ClownsharkBatwing/RES4LYF"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/aria1th/ComfyUI-LogicUtils"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/kijai/ComfyUI-KJNodes"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/rgthree/rgthree-comfy"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/yolain/ComfyUI-Easy-Use"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/cubiq/ComfyUI_essentials"
    )
    .run_commands(
        "comfy node install --fast-deps https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler"
    )
)


def symlink_into_comfy(
    models_root: Path,
    subdir: str,
    source_path: str | Path,
    target_name: str | None = None,
) -> None:
    """Expose a cached model file in the ComfyUI models tree via symlink."""
    source = Path(source_path)
    destination_dir = models_root / subdir
    destination_dir.mkdir(parents=True, exist_ok=True)

    destination = destination_dir / (target_name or source.name)
    if destination.exists() or destination.is_symlink():
        destination.unlink()

    destination.symlink_to(source)


def hf_download_wan22_models():
    """Download the WAN 2.2 base models and bundled lightning LoRAs."""
    from huggingface_hub import hf_hub_download

    cache_dir = Path("/cache")
    models_root = Path("/root/comfy/ComfyUI/models")

    model_specs = [
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp16.safetensors",
            "diffusion_models",
            "wan2.2_i2v_high_noise_14B_fp16.safetensors",
        ),
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp16.safetensors",
            "diffusion_models",
            "wan2.2_i2v_low_noise_14B_fp16.safetensors",
        ),
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/vae/wan_2.1_vae.safetensors",
            "vae",
            "wan_2.1_vae.safetensors",
        ),
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
            "text_encoders",
            "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        ),
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
            "loras",
            "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        ),
        (
            "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
            "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
            "loras",
            "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        ),
    ]

    for repo_id, filename, subdir, target_name in model_specs:
        cached_file = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            cache_dir=cache_dir,
        )
        symlink_into_comfy(models_root, subdir, cached_file, target_name)


def hf_download_custom_loras():
    """Optional template for downloading LoRAs or other add-on model files.

    Add tuples to `loras_to_download` using this shape:
        (repo_id, filename, subdir_under_models)

    Example:
        ("your-hf-user/your-wan22-loras", "example_high_noise_lora.safetensors", "loras")
        ("your-hf-user/your-wan22-loras", "example_low_noise_lora.safetensors", "loras")

    Leave the list empty if you do not want to preload any extra LoRAs into the image.
    The official WAN 2.2 lightning speedup LoRAs are already included by default.
    """
    from huggingface_hub import hf_hub_download

    cache_dir = Path("/cache")
    models_root = Path("/root/comfy/ComfyUI/models")

    loras_to_download = [
        # ("your-hf-user/your-wan22-loras", "example_high_noise_lora.safetensors", "loras"),
        # ("your-hf-user/your-wan22-loras", "example_low_noise_lora.safetensors", "loras"),
    ]

    for repo_id, filename, subdir in loras_to_download:
        cached_file = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            cache_dir=cache_dir,
            # If you need private models, provide HF_TOKEN through a Modal secret.
        )
        symlink_into_comfy(models_root, subdir, cached_file, filename)


# Configure Hugging Face behavior, then preload the WAN 2.2 models and any optional LoRAs.
image = (
    image.env(
        {
            "HF_XET_HIGH_PERFORMANCE": "1",
            # If using private repos, expose HF_TOKEN through a Modal secret.
        }
    )
    .run_function(
        hf_download_wan22_models,
        volumes={"/cache": vol},
        secrets=[modal.Secret.from_name(HF_SECRET_NAME)],
    )
    .run_function(
        hf_download_custom_loras,
        volumes={"/cache": vol},
        secrets=[modal.Secret.from_name(HF_SECRET_NAME)],
    )
)

# Modal app definition for the WAN 2.2 ComfyUI session.
app = modal.App(name=APP_NAME, image=image)


@app.function(
    max_containers=MAX_CONTAINERS,
    gpu=GPU_TYPE,
    volumes={"/cache": vol},
    timeout=TIMEOUT_SECONDS,
    scaledown_window=SCALEDOWN_WINDOW_SECONDS,
)
@modal.concurrent(max_inputs=MAX_INPUTS)
@modal.web_server(WEB_PORT, startup_timeout=WEB_STARTUP_TIMEOUT_SECONDS)
def ui():
    """Launch the ComfyUI web UI on Modal.

    Example:
        modal serve modal_app/comfy_wan22_app.py

    Modal will print a URL that opens the ComfyUI interface.
    """
    subprocess.Popen(
        f"comfy launch -- --listen 0.0.0.0 --port {WEB_PORT}",
        shell=True,
    )
