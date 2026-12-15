"""
MIT License

Copyright (c) 2026 DashIO-Connect

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from __future__ import annotations
import copy

from .control import Control, ControlConfig, ControlPosition, _get_color, _get_icon, _get_device_view_style, _get_color_str
from .enums import Color, Icon, DeviceViewStyle

# The control types the Dash apps show on a mini device view. They ignore others.
MINI_DEVICE_VIEW_CONTROL_TYPES = ("TEXT", "LBL", "DIAL", "SLDR", "BTTN", "DIR", "TBL")


def _percentage(value: int, name: str) -> int:
    if not 0 <= value <= 100:
        raise ValueError(f"{name} must be in the range 0 to 100")
    return value


class MiniDeviceViewConfig(ControlConfig):
    """The layout entry of a MiniDeviceView: a DeviceView's fields without title, numColumns and shareColumn."""
    def __init__(
        self,
        control_id: str,
        style: DeviceViewStyle,
        icon_name: Icon,
        color: Color | str,
        control_title_box_color: Color | str,
        control_title_box_transparency: int,
        control_color: Color | str,
        control_border_color: Color | str,
        control_background_color: Color | str,
        control_title_font_size: int,
        control_max_font_size: int,
        control_background_transparency: int,
        num_grid_columns: int,
        num_grid_rows: int,
        user_tappable_color: Color | str = ''
    ) -> None:
        super().__init__(control_id, None, control_position=None, title_position=None)
        self.cfg["iconName"] = icon_name.value
        self.cfg["style"] = str(style.value)
        self.cfg["color"] = _get_color_str(color)
        self.cfg["ctrlTitleBoxColor"] = _get_color_str(control_title_box_color)
        self.cfg["ctrlTitleBoxTransparency"] = _percentage(control_title_box_transparency, "control_title_box_transparency")
        self.cfg["ctrlColor"] = _get_color_str(control_color)
        self.cfg["ctrlBorderColor"] = _get_color_str(control_border_color)
        self.cfg["ctrlBkgndColor"] = _get_color_str(control_background_color)
        self.cfg["ctrlTitleFontSize"] = control_title_font_size
        self.cfg["ctrlMaxFontSize"] = control_max_font_size
        self.cfg["ctrlBkgndTransparency"] = _percentage(control_background_transparency, "control_background_transparency")
        self.cfg["gridColumns"] = num_grid_columns
        self.cfg["gridRows"] = num_grid_rows
        self.cfg["ctrlUItapColor"] = _get_color_str(user_tappable_color)

    @classmethod
    def from_dict(cls, cfg_dict: dict):
        """Instantiates MiniDeviceViewConfig from a layout's MDVW entry."""
        return cls(cfg_dict["controlID"], *MiniDeviceView._settings_from_cfg_dict(cfg_dict))


class MiniDeviceView(Control):
    """A mini device view: a small, square view of the device, which the Dash apps call a card and show on their Cards screen.

    The app shows one mini device view for each device, with the device's name as its title, so a user sees many
    devices at a glance. It is display only: tapping it opens the device's first DeviceView. It is a view of its
    own, under the layout key MDVW. CFG.numDeviceViews doesn't count it, and its control ID mustn't be the same as
    a DeviceView's. The apps call theirs MDV1.

    It holds Text Boxes, Labels, Dials, Sliders (shown as a bar), Buttons (shown as indicators), Directions and
    Tables. A control can be on a DeviceView and on the mini device view: the device sends its value once and the
    app shows it in both places. Its position on the mini device view is in ratios, 0 to 1, of the square under the title.

    Put the same mini device view in every layout: it doesn't depend on the app's column count.

    Attributes
    ----------
    control_id : str
        The mini device view's ID, e.g. MDV1
    style : DeviceViewStyle
        The style of its controls
    icon : Icon
        The icon shown when the app can't show the mini device view
    color : Color
        Its background color
    control_title_box_color, control_title_box_transparency, control_color, control_border_color,
    control_background_color, control_title_font_size, control_max_font_size, control_background_transparency,
    user_tappable_color :
        The defaults for its controls, as for a DeviceView
    num_grid_columns, num_grid_rows : int
        The grid of the app's mini device view editor, 20 by 20 as the apps make it

    Methods
    -------
    add_control(control, control_position=None) :
        Put a control on the mini device view
    """

    def __init__(
        self,
        control_id="MDV1",
        style=DeviceViewStyle.BASIC,
        icon=Icon.SQUARE,
        color: Color | str = Color.BLACK,
        control_title_box_color: Color | str = Color.BLACK,
        control_title_box_transparency=0,
        control_color: Color | str = Color.WHITE_SMOKE,
        control_border_color: Color | str = Color.WHITE_SMOKE,
        control_background_color: Color | str = Color.BLACK,
        control_title_font_size=16,
        control_max_font_size=20,
        control_background_transparency=0,
        num_grid_columns=20,
        num_grid_rows=20,
        user_tappable_color: Color | str = '',
    ):
        super().__init__("MDVW", control_id)
        self._configs.append(
            MiniDeviceViewConfig(
                control_id,
                style,
                icon,
                color,
                control_title_box_color,
                control_title_box_transparency,
                control_color,
                control_border_color,
                control_background_color,
                control_title_font_size,
                control_max_font_size,
                control_background_transparency,
                num_grid_columns,
                num_grid_rows,
                user_tappable_color
            )
        )

    @staticmethod
    def _settings_from_cfg_dict(cfg_dict: dict) -> tuple:
        """The settings of a layout's MDVW entry, in the constructor's order after control_id. The apps leave out
        settings they haven't set, so missing ones get the defaults."""
        return (
            _get_device_view_style(cfg_dict.get("style", DeviceViewStyle.BASIC.value)),
            _get_icon(cfg_dict.get("iconName", Icon.SQUARE.value)),
            _get_color(cfg_dict.get("color", "BLACK")),
            _get_color(cfg_dict.get("ctrlTitleBoxColor", "BLACK")),
            cfg_dict.get("ctrlTitleBoxTransparency", 0),
            _get_color(cfg_dict.get("ctrlColor", "WHITE_SMOKE")),
            _get_color(cfg_dict.get("ctrlBorderColor", "WHITE_SMOKE")),
            _get_color(cfg_dict.get("ctrlBkgndColor", "BLACK")),
            cfg_dict.get("ctrlTitleFontSize", 16),
            cfg_dict.get("ctrlMaxFontSize", 20),
            cfg_dict.get("ctrlBkgndTransparency", 0),
            cfg_dict.get("gridColumns", 20),
            cfg_dict.get("gridRows", 20),
            _get_color(cfg_dict.get("ctrlUItapColor", '')),
        )

    @classmethod
    def from_cfg_dict(cls, cfg_dict: dict):
        """Instantiates MiniDeviceView from a layout's MDVW entry

        Parameters
        ----------
        cfg_dict : dict
            A dictionary usually loaded from a config json from the Dash app

        Returns
        -------
        MiniDeviceView
        """
        return cls(cfg_dict["controlID"], *cls._settings_from_cfg_dict(cfg_dict))

    def add_control(self, control: Control, control_position: ControlPosition | None = None) -> ControlConfig:
        """Put a control on the mini device view.

        A control not yet on a view is moved onto it. A control already on a DeviceView (add it to its DeviceView
        first) gets a second layout entry, a copy of its first with this mini device view as its parent, so it
        shows in both places under the same control ID.

        Parameters
        ----------
        control : Control
            A TextBox, Label, Dial, Slider, Button, Direction or Table.
        control_position : ControlPosition, optional
            Where it goes, in ratios of the square under the title, 0 to 1. Without it the control keeps the
            position of its first layout entry.

        Returns
        -------
        ControlConfig
            The control's entry on the mini device view, e.g. to change its title there:
            ``mini.add_control(dial, position).cfg["title"] = "Temp"``
        """
        if control.ctrl_type not in MINI_DEVICE_VIEW_CONTROL_TYPES:
            raise ValueError(f"A mini device view can't hold a {control.ctrl_type} ({control.control_id}). "
                             f"It holds {', '.join(MINI_DEVICE_VIEW_CONTROL_TYPES)}.")
        config = control._configs[0]
        if config.parent_id:
            config = copy.deepcopy(config)
            control.add_config(config)
        config.parent_id = self.control_id
        if control_position is not None:
            config.update_position(control_position)
        return config
