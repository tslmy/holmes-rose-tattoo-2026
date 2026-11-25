"""Stage-1 ControlNet renderer for the `hero-poses` controlnet-klein route.

Runs under ANOTHER Python (the mflux tool's), so it imports nothing from the remaster
package; the mflux imports live inside main(). The model is loaded once, then every
frame of the manifest is rendered independently:

    python -I zimage_stage1.py manifest.json

The manifest is {"model": str, "steps": int, "seed": int, "controlnet_strength": float,
"canny_strength": float, "width": int, "height": int,
 "frames": [{"control": path, "prompt": str, "out": path}, ...]}.

A frame whose "out" file already exists is skipped (the stage-1 cache), so a re-run
after a failed job does not redo hours of rendering. Each frame is saved to
"out" + ".tmp.png" and renamed, so a killed run leaves no partial file. One line per
frame with its seconds, flushed.
"""

import json
import sys
import time
from pathlib import Path


def main() -> None:
    manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    from mflux.models.common.config import ModelConfig
    from mflux.models.z_image.variants.controlnet.control_types import ControlSpec, ControlType
    from mflux.models.z_image.variants.controlnet.z_image_turbo_controlnet import ZImageTurboControlnet

    model = ZImageTurboControlnet(model_config=ModelConfig.z_image_turbo_controlnet_union_2_1(),
                                  model_path=manifest["model"])
    for frame in manifest["frames"]:
        out = Path(frame["out"])
        if out.exists():
            print(f"frame {out.name}: cached, skipped", flush=True)
            continue
        started = time.monotonic()
        image = model.generate_image(seed=manifest["seed"], prompt=frame["prompt"],
                                     controls=[ControlSpec(type=ControlType.canny, image_path=Path(frame["control"]),
                                                            strength=manifest["canny_strength"])],
                                     num_inference_steps=manifest["steps"], width=manifest["width"],
                                     height=manifest["height"],
                                     controlnet_strength=manifest["controlnet_strength"])
        tmp = out.with_name(out.name + ".tmp.png")
        image.image.save(tmp)
        tmp.rename(out)
        print(f"frame {out.name}: {time.monotonic() - started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
