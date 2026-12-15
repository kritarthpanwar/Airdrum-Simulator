"""Dear PyGui control panel: live stats and tuning next to the camera view.

The panel runs in the same thread as the OpenCV loop. Each pass of the main
loop calls ``ControlPanel.render()`` once, which draws one Dear PyGui frame
without blocking (vsync is off), so the panel never slows down tracking.
"""

from __future__ import annotations

from typing import Callable

import dearpygui.dearpygui as dpg

from config import PADS


class ControlPanel:
    def __init__(
        self,
        detector,
        camera,
        renderer,
        on_test: Callable[[], None],
        on_reset: Callable[[], None],
    ) -> None:
        self._detector = detector
        self._camera = camera
        self._renderer = renderer
        self._on_test = on_test
        self._on_reset = on_reset
        self._quit_requested = False

        dpg.create_context()
        with dpg.window(tag="airdrum_panel"):
            dpg.add_text("Performance")
            dpg.add_separator()
            dpg.add_text("FPS: --", tag="fps")
            dpg.add_text("Processing latency: -- ms", tag="latency")
            dpg.add_text("Hands tracked: 0", tag="hands")
            dpg.add_text("Total hits: 0", tag="hits")
            dpg.add_text("Blocked by cooldown: 0", tag="suppressed")

            dpg.add_spacer(height=8)
            dpg.add_text("Tuning")
            dpg.add_separator()
            dpg.add_text("Strike threshold (px/frame, lower = more sensitive)")
            dpg.add_slider_float(
                width=-1,
                tag="threshold",
                default_value=detector.velocity_threshold,
                min_value=5.0,
                max_value=80.0,
                format="%.0f",
                callback=lambda _s, v: setattr(self._detector, "velocity_threshold", float(v)),
            )
            dpg.add_text("Pad cooldown (ms)")
            dpg.add_slider_int(
                width=-1,
                tag="cooldown",
                default_value=int(detector.cooldown_ms),
                min_value=0,
                max_value=400,
                callback=lambda _s, v: setattr(self._detector, "cooldown_ms", int(v)),
            )
            dpg.add_checkbox(
                label="Mirror camera",
                tag="mirror",
                default_value=camera.mirror,
                callback=lambda _s, v: setattr(self._camera, "mirror", bool(v)),
            )
            dpg.add_checkbox(
                label="Show hand skeleton",
                tag="skeleton",
                default_value=renderer.show_skeleton,
                callback=lambda _s, v: setattr(self._renderer, "show_skeleton", bool(v)),
            )

            dpg.add_spacer(height=8)
            dpg.add_text("Pads")
            dpg.add_separator()
            with dpg.table(header_row=True, borders_innerH=True, borders_outerH=True):
                dpg.add_table_column(label="Pad")
                dpg.add_table_column(label="Hits")
                for pad in PADS:
                    with dpg.table_row():
                        dpg.add_text(pad.label)
                        dpg.add_text("0", tag=f"pad_{pad.id}")

            dpg.add_spacer(height=8)
            with dpg.group(horizontal=True):
                dpg.add_button(label="Test snare", callback=lambda: self._on_test())
                dpg.add_button(label="Reset counters", callback=lambda: self._on_reset())
                dpg.add_button(label="Quit", callback=self._request_quit)

        dpg.create_viewport(title="AirDrum Controls", width=400, height=640)
        dpg.setup_dearpygui()
        dpg.set_viewport_vsync(False)
        dpg.show_viewport()
        dpg.set_primary_window("airdrum_panel", True)

    def _request_quit(self) -> None:
        self._quit_requested = True

    @property
    def running(self) -> bool:
        return not self._quit_requested and dpg.is_dearpygui_running()

    def update(
        self,
        fps: float,
        latency_ms: float,
        hands: int,
        total_hits: int,
        pad_hits: dict[str, int],
    ) -> None:
        dpg.set_value("fps", f"FPS: {fps:.1f}")
        dpg.set_value("latency", f"Processing latency: {latency_ms:.1f} ms")
        dpg.set_value("hands", f"Hands tracked: {hands}")
        dpg.set_value("hits", f"Total hits: {total_hits}")
        dpg.set_value("suppressed", f"Blocked by cooldown: {self._detector.suppressed}")
        for pad in PADS:
            dpg.set_value(f"pad_{pad.id}", str(pad_hits.get(pad.id, 0)))
        # Keep widgets in step with keyboard shortcuts in the camera window.
        dpg.set_value("threshold", self._detector.velocity_threshold)
        dpg.set_value("cooldown", int(self._detector.cooldown_ms))
        dpg.set_value("mirror", self._camera.mirror)
        dpg.set_value("skeleton", self._renderer.show_skeleton)

    def render(self) -> None:
        dpg.render_dearpygui_frame()

    def close(self) -> None:
        dpg.destroy_context()
