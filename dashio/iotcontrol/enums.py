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
from enum import Enum


class ConnectionState(Enum):
    """
    Used for MQTT and DashConnections
    """
    CONNECTED = 0
    CONNECTING = 1
    DISCONNECTED = 2


class ControlName(Enum):
    """
    All the control names
    """
    AVD = "AVD"
    DVVW = "DVVW"
    MDVW = "MDVW"
    MENU = "MENU"
    BTGP = "BTGP"
    BTTN = "BTTN"
    TEXT = "TEXT"
    CHRT = "CHRT"
    GRPH = "CHRT"  # The old name for CHRT, kept so existing code still runs
    DIAL = "DIAL"
    CLR = "CLR"
    TGRPH = "TGRPH"
    KNOB = "KNOB"
    SLCTR = "SLCTR"
    SLDR = "SLDR"
    DIR = "DIR"
    LOG = "LOG"
    LBL = "LBL"
    MAP = "MAP"
    TABLE = "TBL"


class Icon(Enum):
    """
    All the Icons
    """
    NONE = "None"
    DOT = "Dot"
    UP = "Up"
    DOWN = "Down"
    LEFT = "Left"
    RIGHT = "Right"
    UP_LEFT = "Up Left"
    DOWN_LEFT = "Down Left"
    DOWN_RIGHT = "Down Right"
    UP_RIGHT = "Up Right"
    LEFT_DOUBLE = "Left Double"
    RIGHT_DOUBLE = "Right Double"
    BEGINNING = "Beginning"
    END = "End"
    PAUSE = "Pause"
    STOP = "Stop"
    PLAY = "Play"
    COG = "Cog"
    LIGHT_BULB = "Light Bulb"
    SPOTLIGHT = "Spotlight"
    ON_OFF = "On Off"
    REFRESH = "Refresh"
    TRASH = "Trash"
    MUSIC = "Music"
    SOUND = "Sound"
    SOUND_OFF = "Sound Off"
    BELL = "Bell"
    BELL_OFF = "Bell Off"
    ATTENTION_1 = "Attention 1"
    ATTENTION_2 = "Attention 2"
    CIRCLE = "Circle"
    SQUARE = "Square"
    TRIANGLE = "Triangle"
    TICK = "Tick"
    CROSS = "Cross"
    MAIL = "Mail"
    BOAT = "Boat"
    SAILBOAT = "Sailboat"
    CAR = "Car"
    BRIGHTNESS = "Brightness"
    TEMPERATURE = "Temperature"
    CLOUD = "Cloud"
    WEATHER = "Weather"
    LIGHTNING = "Lightning"
    DOOROPEN = "Door Open"
    DOORCLOSED = "Door Closed"
    BEDROOM = "Bedroom"
    GARAGE = "Garage"
    HOUSE = "House"
    LED = "LED"
    PADLOCK = "Padlock"
    PROPELLER_1 = "Propeller 1"
    PROPELLER_2 = "Propeller 2"
    FAN = "Fan"
    MENU = "Menu"
    ZOOM_IN = "Zoom In"
    ZOOM_OUT = "Zoom Out"
    RIGHT_DOUBLE_2 = "Right Double 2"
    LOCATION = "Location"
    DIRECTION = "Direction"
    SWITCH = "Switch"
    GROUP = "Group"
    EVENT_LOG = "Event Log"


class SoundName(Enum):
    """Sound names"""
    DEFAULT = "Default"
    QUIET = "Quiet"
    BELL = "Bell"
    DOORBELL1 = "Door Bell 1"
    DOORBELL2 = "Door Bell 2"
    ALARM = "Alarm"
    ALERT = "Alert"
    BEEP = "Beep"
    CLICK = "Click"
    COW = "Cow"
    OVERSPEED = "Overspeed"
    SADTRUMPET = "Sad Trumpet"
    SADTRUMPED = "Sad Trumpet"  # Alias for the old misspelt name
    SHIPHORN = "Ship Horn"
    SQUEAKY = "Squeaky"
    SLAP = "Slap"
    WHIP1 = "Whip 1"
    WHIP2 = "Whip 2"
    PLOP = "Plop"
    PLOPPLIPPLIP = "Plop Plip Plip"
    SWITCH = "Switch"
    WHOOSH = "Whoosh"
    BOING = "Boing"


class ButtonStyle(Enum):
    """Button Styles"""
    BASIC = "basic"
    HIGHLIGHT = "highlight"


class CaptionMode(Enum):
    """TextBox Caption Mode"""
    MSG = "MSG"
    SENT = "SENT"


class DialMode(Enum):
    """Dial modes"""
    MSG = "MSG"
    FOLLOW = "FOLLOW"


class BarMode(Enum):
    """Dial modes"""
    MSG = "MSG"
    FOLLOW = "FOLLOW"


class MenuStyle(Enum):
    """Menu Styles"""
    BASIC = "basic"
    HIGHLIGHT = "highlight"


class ButtonGroupStyle(Enum):
    """Button Group Styles"""
    BASIC = "basic"
    HIGHLIGHT = "highlight"


class DeviceViewStyle(Enum):
    """DeviceView Styles"""
    BASIC = "BASIC"
    BORDERS = "BORDERS"


class ColorPickerStyle(Enum):
    """Picker styles"""
    WHEEL = "Wheel"
    SPECTRUM = "Spectrum"


class LabelStyle(Enum):
    """Label styles"""
    BASIC = "BASIC"
    GROUP = "GROUP"
    BORDER = "BORDER"
    FILL = "FILL"


class KnobStyle(Enum):
    """Knob styles"""
    NORMAL = "NORMAL"
    PAN = "PAN"


class Precision(Enum):
    """Precisions"""
    OFF = 0
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6


class TitlePosition(Enum):
    """Title positions"""
    NONE = "None"
    TOP = "Top"
    TOPLEFT = "Topleft"
    BOTTOM = "Bottom"


class ButtonState(Enum):
    """Button states"""
    ON = "ON"
    OFF = "OFF"
    FLASH = "FLASH"


class Keyboard(Enum):
    """Keyboards"""
    NONE = "NONE"
    ALL = "ALL"
    NUM = "NUM"
    DATE = "DATE"
    TIME = "TIME"
    DATETIME = "DATETIME"
    INTVL = "INTVL"
    INT = "INT"
    HEX = "HEX"


class TextFormat(Enum):
    """Text formats"""
    NONE = "NONE"
    NUM = "NUM"
    DATETIME = "DATETIME"
    DTLONG = "DTLONG"
    INTVL = "INTVL"
    LOG = "LOG"
    SUBS = "SUBS"


class TextAlignment(Enum):
    """Text alignments"""
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


class SliderBarStyle(Enum):
    """Slider bar types"""
    SEG = "seg"
    SOLID = "solid"


class DialNumberPosition(Enum):
    """Dial number positions"""
    OFF = "off"
    LEFT = "left"
    RIGHT = "right"
    CENTER = "center"


class DialStyle(Enum):
    """Dial styles"""
    PIE = "pie"
    PIEINV = "pieinv"
    BAR = "bar"


class DirectionStyle(Enum):
    """Direction styles"""
    NSEW = "nsew"
    DEG = "deg"
    DEGPS = "degps"


class ChartLineType(Enum):
    """Graph line types"""
    LINE = "LINE"
    BAR = "BAR"
    SEGBAR = "SEGBAR"
    PEAKBAR = "PEAKBAR"
    DELETE = "DEL"


class ChartXAxisLabelsStyle(Enum):
    """Graph X axis label styles"""
    ON = "on"
    BETWEEN = "between"


class TimeGraphLineType(Enum):
    """Time graph line types"""
    LINE = "LINE"
    BAR = "BAR"
    BOOL = "BOOL"
    DEL = "DEL"


class TimeGraphPositionOfKey(Enum):
    """Time graph positions of key"""
    TOPLEFT = "Top Left"
    TOPRIGHT = "Top Right"


class Color(Enum):
    """Colors"""
    BLACK = 0
    WHITE = 1
    MAROON = 2
    SIENNA = 3
    RED = 4
    ORANGE_RED = 5
    DEEPPINK = 6
    ORANGE = 7
    GOLD = 8
    YELLOW = 9
    GREEN = 10
    SEA_GREEN = 11
    LIME = 12
    LIGHT_GREEN = 13
    SPRING_GREEN = 14
    OLIVE = 15
    MIDNIGHT_BLUE = 16
    NAVY_BLUE = 17
    BLUE = 18
    ROYAL_BLUE = 19
    STEEL_BLUE = 20
    SKY_BLUE = 21
    AQUA = 22
    TURQUOISE = 23
    TEAL = 24
    DARK_SLATE_GRAY = 25
    PURPLE = 26
    SLATE_BLUE = 27
    BLUE_VIOLET = 28
    FUSCIA = 29
    VIOLET = 30
    PINK = 31
    ROSY_BROWN = 32
    BISQUE = 33
    SEA_SHELL = 34
    LAVENDER = 35
    SLATE_GRAY = 36
    DIM_GRAY = 37
    GRAY = 38
    DARK_GRAY = 39
    SILVER = 40
    LIGHT_GRAY = 41
    GAINSBORO = 42
    GHOST_WHITE = 43
    WHITE_SMOKE = 44
    DARK_RED = 45
    BROWN = 46
    FIREBRICK = 47
    CRIMSON = 48
    TOMATO = 49
    CORAL = 50
    INDIAN = 51
    LIGHT_CORAL = 52
    DARK_SALMON = 53
    SALMON = 54
    LIGHT_SALMON = 55
    DARK_ORANGE = 56
    DARK_GOLDEN_ROD = 57
    GOLDEN_ROD = 58
    PALE_GOLDEN_ROD = 59
    DARK_KHAKI = 60
    KHAKI = 61
    YELLOW_GREEN = 62
    DARK_OLIVE_GREEN = 63
    OLIVE_DRAB = 64
    LAWN_GREEN = 65
    CHARTREUSE = 66
    GREEN_YELLOW = 67
    DARK_GREEN = 68
    FOREST_GREEN = 69
    LIME_GREEN = 70
    PALE_GREEN = 71
    DARK_SEA_GREEN = 72
    MEDIUM_SPRING_GREEN = 73
    MEDIUM_AQUAMARINE = 74
    MEDIUM_SEA_GREEN = 75
    LIGHT_SEA_GREEN = 76
    DARK_CYAN = 77
    CYAN = 78
    LIGHT_CYAN = 79
    DARK_TURQUOISE = 80
    MEDIUM_TURQUOISE = 81
    PALE_TURQUOISE = 82
    AQUAMARINE = 83
    POWDER_BLUE = 84
    CADET_BLUE = 85
    CORNFLOWER_BLUE = 86
    DEEP_SKY_BLUE = 87
    DODGER_BLUE = 88
    LIGHT_BLUE = 89
    LIGHT_SKY_BLUE = 90
    DARK_BLUE = 91
    MEDIUM_BLUE = 92
    INDIGO = 93
    DARK_SLATE_BLUE = 94
    MEDIUM_SLATE_BLUE = 95
    MEDIUM_PURPLE = 96
    DARK_MAGENTA = 97
    DARK_VIOLET = 98
    DARK_ORCHID = 99
    MEDIUM_ORCHID = 100
    THISTLE = 101
    PLUM = 102
    ORCHID = 103
    MEDIUM_VIOLET_RED = 104
    PALE_VIOLET_RED = 105
    HOT_PINK = 106
    LIGHT_PINK = 107
    ANTIQUE_WHITE = 108
    BEIGE = 109
    BLANCHED_ALMOND = 110
    WHEAT = 111
    CORN_SILK = 112
    LEMON_CHIFFON = 113
    LIGHT_GOLDEN_ROD_YELLOW = 114
    LIGHT_YELLOW = 115
    SADDLE_BROWN = 116
    CHOCOLATE = 117
    PERU = 118
    SANDY_BROWN = 119
    BURLY_WOOD = 120
    TAN = 121
    MOCCASIN = 122
    NAVAJO_WHITE = 123
    PEACH_PUFF = 124
    MISTY_ROSE = 125
    LAVENDER_BLUSH = 126
    LINEN = 127
    OLD_LACE = 128
    PAPAYA_WHIP = 129
    MINT_CREAM = 130
    LIGHT_SLATE_GRAY = 131
    LIGHT_STEEL_BLUE = 132
    FLORAL_WHITE = 133
    ALICE_BLUE = 134
    HONEYDEW = 135
    IVORY = 136
    AZURE = 137
    SNOW = 138
