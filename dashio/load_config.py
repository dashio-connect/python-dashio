"""
MIT License

Copyright (c) 2020 DashIO-Connect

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
import json
import base64
import zlib

from .iotcontrol import (
    Label,
    DeviceView, DeviceViewConfig,
    MiniDeviceView, MiniDeviceViewConfig,
    Menu, MenuConfig,
    ButtonGroup, ButtonGroupConfig,
    Button, ButtonConfig,
    TextBox, TextBoxConfig,
    Chart, ChartConfig,
    Dial, DialConfig,
    ColorPicker, ColorPickerConfig,
    TimeGraph, TimeGraphConfig,
    Selector,
    Slider, SliderConfig,
    Direction, DirectionConfig,
    EventLog,
    Knob, KnobConfig,
    AudioVisualDisplay, ControlConfig,
    Map, Table, TableConfig
)

CONTROL_INSTANCE_DICT = {
    "AVD": AudioVisualDisplay,
    "DVVW": DeviceView,
    "MDVW": MiniDeviceView,
    "MENU": Menu,
    "BTGP": ButtonGroup,
    "BTTN": Button,
    "TEXT": TextBox,
    "CHRT": Chart,
    "DIAL": Dial,
    "CLR": ColorPicker,
    "TGRPH": TimeGraph,
    "KNOB": Knob,
    "SLCTR": Selector,
    "SLDR": Slider,
    "DIR": Direction,
    "LOG": EventLog,
    "LBL": Label,
    "MAP": Map,
    "TBL": Table
}

CONFIG_INSTANCE_DICT = {
    "AVD": ControlConfig,
    "DVVW": DeviceViewConfig,
    "MDVW": MiniDeviceViewConfig,
    "MENU": MenuConfig,
    "BTGP": ButtonGroupConfig,
    "BTTN": ButtonConfig,
    "TEXT": TextBoxConfig,
    "CHRT": ChartConfig,
    "DIAL": DialConfig,
    "CLR": ColorPickerConfig,
    "TGRPH": TimeGraphConfig,
    "KNOB": KnobConfig,
    "SLCTR": ControlConfig,
    "SLDR": SliderConfig,
    "DIR": DirectionConfig,
    "LOG": ControlConfig,
    "LBL": ControlConfig,
    "MAP": ControlConfig,
    "TBL": TableConfig
}


def decode_cfg64(cfg: str) -> dict:
    """decodes a CFG from iotdasboard app

    Parameters
    ----------
    cfg : str
        A base64 zipped json

    Returns
    -------
    dict
        A dictionary representing the cfg.
    """
    if not cfg:
        return {}
    ztmp_b = base64.b64decode(cfg)
    tmp_b = zlib.decompress(ztmp_b, wbits=-9)  # Deal with missing header
    try:
        cfg_dict = json.loads(tmp_b)
    except json.JSONDecodeError:
        return {}
    return cfg_dict


def encode_cfg64(cfg: dict) -> str:
    """Encodes cfg dictionary into C64 string

    Args:
        cfg (dict): the config as sent to the IoTDashboard app

    Returns:
        str: the cfg encoded as C64 format
    """
    cfg_json = json.dumps(cfg)
    compress = zlib.compressobj(9, zlib.DEFLATED, -15, zlib.DEF_MEM_LEVEL, zlib.Z_DEFAULT_STRATEGY)
    tmp_z = compress.compress(cfg_json.encode())
    tmp_z += compress.flush()
    return base64.b64encode(tmp_z).decode()


def generate_cfg64(*controls, cfg_rev: int = 1) -> str:
    """Generates a CFG64 layout from controls, without needing a Device.

    Use it to build a layout for each Dash app column count from controls created with that layout's
    positions, then load each into the device with device.add_cfg64(cfg64, column_no). Controls for different
    layouts are separate instances that share control IDs, so the layouts are independent.

    Args:
        *controls: The controls in the layout, including its DeviceViews.
        cfg_rev (int, optional): The cfgRev for the layout. Defaults to 1.

    Returns:
        str: the layout encoded as C64 format

    Example:
        view = dashio.DeviceView("main", "Main")
        dial = dashio.Dial("temp", "Temperature", control_position=dashio.ControlPosition(0.0, 0.0, 1.0, 0.3))
        view.add_control(dial)
        device.add_control(view)
        device.add_control(dial)
        device.add_cfg64(dashio.generate_cfg64(view, dial), 1)
    """
    cfg = {"CFG": {"deviceSetup": "", "cfgRev": cfg_rev, "numDeviceViews": 0}}
    for control in controls:
        if control.ctrl_type == "ALM":
            continue
        cfg.setdefault(control.ctrl_type, []).extend(control.get_cfg64([]))
    cfg["CFG"]["numDeviceViews"] = len(cfg.get("DVVW", []))
    return encode_cfg64(cfg)


def get_control_from_config(control_type: str, control_id: str, cfg_dict: dict):
    """Returns a control object instantiated from cfg_dict

    Parameters
    ----------
    control_type : str
        The control type of the control within the dict to return
    control_id : str
        The control_id of the control within the dict to instantiate
    cfg_dict : dict
        dictionary of the CFG loaded by decode_cfg from a CFG64 or json

    Returns
    -------
        A control object.
    """
    control_list = cfg_dict[control_type]
    if isinstance(control_list, list):
        for control in control_list:
            if control["controlID"] == control_id:
                return CONTROL_INSTANCE_DICT[control_type].from_cfg_dict(control)
    raise ValueError(f"Control with control_id: {control_id} not found")


def get_control_dict_from_config(control_type: str, control_id: str, cfg_dict: dict) -> dict:
    """Returns a control config dictionary from cfg_dict

    Parameters
    ----------
    control_type : str
        The control type of the control within the dict to return
    control_id : str
        The control_id of the control within the dict to return
    cfg_dict : dict
        dictionary of the CFG loaded by decode_cfg from a CFG64 or json

    Returns
    -------
        A dictionary for a control.
    """
    control_list = cfg_dict[control_type]
    if isinstance(control_list, list):
        for control in control_list:
            if control["controlID"] == control_id:
                return control
    raise ValueError(f"Control with control_id: {control_id} not found")


def load_all_controls_from_config(device, cfg_dict):
    """Loads all the controls in cfg_dict into device.

    Parameters
    ----------
    device : Dashio.Device
        The device to attach the controls to
    cfg_dict : Dict
        dictionary of the CFG loaded by decode_cfg from a CFG64 or json

    """
    device.add_cfg64(cfg_dict)
