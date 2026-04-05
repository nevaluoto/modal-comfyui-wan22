# modal-comfyui-wan22

Minimal project scaffold for running ComfyUI on Modal with WAN2.2-based video generation.

## Project Layout

```text
modal-comfyui-wan22/
|-- README.md
|-- .env.example
|-- requirements.txt
|-- modal_app/
|   |-- comfy_wan22_app.py
```

## Notes

- `modal_app/` contains the Modal entrypoint and image/runtime definitions.
- `modal_app/comfy_wan22_app.py` is the starter WAN 2.2 ComfyUI app for Modal.
- `requirements.txt` contains the Python packages installed into the Modal image.
- `.env.example` shows the instance settings you can override locally while keeping the current values as defaults.

This project stays intentionally small because ComfyUI, models, and custom nodes are installed inside the Modal image rather than stored as local project folders.

## Run Locally

From the project root, install the local CLI dependencies you need to launch the Modal app:

```bash
pip install -r requirements.txt modal python-dotenv
```

If you want to override the default instance settings, create a `.env` file in the project root based on `.env.example`.

Then start the Modal app locally with:

```bash
modal serve modal_app/comfy_wan22_app.py
```

If you want to deploy it instead of running it in serve mode, use:

```bash
modal deploy modal_app/comfy_wan22_app.py
```

Make sure you are authenticated with Modal first:

```bash
modal setup
```

## Environment Configuration

Create a `.env` file in the project root if you want to override the default Modal instance settings.

Supported variables:

- `WAN22_VOLUME_NAME`
- `WAN22_APP_NAME`
- `WAN22_GPU`
- `WAN22_MAX_CONTAINERS`
- `WAN22_MAX_INPUTS`
- `WAN22_TIMEOUT`
- `WAN22_SCALEDOWN_WINDOW`
- `WAN22_WEB_PORT`
- `WAN22_WEB_STARTUP_TIMEOUT`
- `WAN22_HF_SECRET_NAME`
