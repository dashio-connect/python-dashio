import unittest

from dashio import (Color, ControlPosition, Device, DeviceView, Dial, Icon, Knob, MiniDeviceView, Table, TextBox, decode_cfg64,
                    generate_cfg64)
from dashio.load_config import CONTROL_INSTANCE_DICT


def make_controls():
    """A DeviceView with a Dial and a TextBox, and a mini device view with the Dial and a Text Box of its own."""
    view = DeviceView("main", "Main")
    dial = Dial("temp", "Temperature", control_position=ControlPosition(0.0, 0.0, 1.0, 0.3))
    view.add_control(dial)
    status = TextBox("status", "Status", control_position=ControlPosition(0.0, 0.3, 1.0, 0.1))
    view.add_control(status)
    mini = MiniDeviceView("MDV1", icon=Icon.TEMPERATURE, color=Color.DARK_BLUE)
    mini.add_control(dial, ControlPosition(0.0, 0.0, 1.0, 0.6))
    note = TextBox("note", "Note", control_position=ControlPosition(0.0, 0.7, 1.0, 0.3))
    mini.add_control(note)
    return view, mini, dial, status, note


class TestMiniDeviceView(unittest.TestCase):
    def test_cfg_fields(self):
        cfg = MiniDeviceView().get_cfg64([])[0]
        self.assertEqual(cfg["controlID"], "MDV1")
        self.assertEqual((cfg["gridColumns"], cfg["gridRows"]), (20, 20))
        for key in ("title", "numColumns", "shareColumn"):
            self.assertNotIn(key, cfg)
        for key in ("iconName", "color", "style", "ctrlMaxFontSize", "ctrlBorderColor", "ctrlColor", "ctrlBkgndColor",
                    "ctrlBkgndTransparency", "ctrlTitleFontSize", "ctrlTitleBoxColor", "ctrlTitleBoxTransparency", "ctrlUItapColor"):
            self.assertIn(key, cfg)

    def test_round_trip(self):
        mini = MiniDeviceView("MDV2", icon=Icon.TEMPERATURE, color=Color.DARK_BLUE, control_background_transparency=50)
        cfg = mini.get_cfg64([])[0]
        self.assertEqual(MiniDeviceView.from_cfg_dict(cfg).get_cfg64([])[0], cfg)

    def test_from_app_entry_with_missing_fields(self):
        # The apps leave out settings they haven't set.
        mini = MiniDeviceView.from_cfg_dict({"controlID": "MDV1", "iconName": "Temperature", "gridColumns": 20, "gridRows": 20})
        self.assertEqual(mini.control_id, "MDV1")
        self.assertEqual(mini.get_cfg64([])[0]["iconName"], Icon.TEMPERATURE.value)

    def test_registered_as_mdvw(self):
        self.assertIs(CONTROL_INSTANCE_DICT["MDVW"], MiniDeviceView)

    def test_control_on_device_view_and_mini_view(self):
        _, _, dial, _, _ = make_controls()
        entries = dial.get_cfg64([])
        self.assertEqual([entry["parentID"] for entry in entries], ["main", "MDV1"])
        self.assertEqual([entry["controlID"] for entry in entries], ["temp", "temp"])
        self.assertEqual(entries[0]["heightRatio"], 0.3)
        self.assertEqual(entries[1]["heightRatio"], 0.6)

    def test_control_only_on_mini_view(self):
        _, _, _, _, note = make_controls()
        entries = note.get_cfg64([])
        self.assertEqual([entry["parentID"] for entry in entries], ["MDV1"])
        self.assertEqual(entries[0]["yPositionRatio"], 0.7)

    def test_title_on_mini_view(self):
        view = DeviceView("main", "Main")
        dial = Dial("temp", "Temperature", control_position=ControlPosition(0.0, 0.0, 1.0, 0.3))
        view.add_control(dial)
        MiniDeviceView().add_control(dial, ControlPosition(0.0, 0.0, 1.0, 0.5)).cfg["title"] = "Temp"
        self.assertEqual([entry["title"] for entry in dial.get_cfg64([])], ["Temperature", "Temp"])

    def test_holds_a_table(self):
        table = Table("procs", "Processes", columns=2)
        MiniDeviceView().add_control(table, ControlPosition(0.0, 0.0, 1.0, 1.0))
        self.assertEqual([entry["parentID"] for entry in table.get_cfg64([])], ["MDV1"])

    def test_refuses_other_control_types(self):
        with self.assertRaises(ValueError):
            MiniDeviceView().add_control(Knob("k1", "Knob"))


class TestMiniDeviceViewLayouts(unittest.TestCase):
    def setUp(self):
        self.device = Device("DEVICETYPE", "DEVICEID", "DEVICENAME")

    def tearDown(self):
        self.device.close()

    def add_controls(self):
        controls = make_controls()
        for control in controls:
            self.device.add_control(control)
        return controls

    def request_cfg(self, num_columns=1):
        reply = self.device._make_cfg64(["", "DEVICEID", "DASHID", str(num_columns)])
        return decode_cfg64(reply.rstrip("\n").rpartition("\t")[2])

    def test_generated_layout(self):
        self.add_controls()
        cfg = self.request_cfg()
        self.assertEqual([entry["controlID"] for entry in cfg["MDVW"]], ["MDV1"])
        self.assertEqual(cfg["CFG"]["numDeviceViews"], 1)
        self.assertEqual([entry["parentID"] for entry in cfg["DIAL"]], ["main", "MDV1"])

    def test_generate_cfg64(self):
        cfg = decode_cfg64(generate_cfg64(*make_controls()))
        self.assertEqual(cfg["CFG"]["numDeviceViews"], 1)
        self.assertEqual(len(cfg["MDVW"]), 1)
        self.assertEqual(sorted(entry["controlID"] for entry in cfg["TEXT"]), ["note", "status"])

    def test_loaded_layout_round_trip(self):
        controls = self.add_controls()
        self.device.add_cfg64(generate_cfg64(*controls), 1)
        self.assertEqual(self.request_cfg()["MDVW"], controls[1].get_cfg64([]))

    def test_status_sends_shared_control_once(self):
        _, _, dial, _, _ = self.add_controls()
        dial.dial_value = 21.5
        status = self.device._make_status([])
        self.assertEqual(status.count("DIAL\\ttemp"), 1)
        self.assertIn("note", status)

    def test_layout_hash_includes_mini_view(self):
        self.add_controls()
        without = self.device.get_cfg_hash()
        mini = self.device.controls_dict["MDVW\tMDV1"]
        mini._configs[0].cfg["gridRows"] = 10
        self.assertNotEqual(self.device.get_cfg_hash(), without)


if __name__ == '__main__':
    unittest.main()
