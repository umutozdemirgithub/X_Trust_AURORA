"""S001-C design tokens. This module deliberately has no Qt dependency."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Theme:
    background: str
    surface: str
    elevated: str
    text: str
    muted: str
    primary: str
    secondary: str
    border: str
    focus: str
    success: str
    warning: str
    danger: str
    glow: str

DARK_MIDNIGHT = Theme(
    background="#080F1E", surface="#111D30", elevated="#1B3049",
    text="#F2F6FD", muted="#B8C9DB", primary="#62DBF4",
    secondary="#BB9EFF", border="#30465E", focus="#78E7FF",
    success="#7EE6C3", warning="#FFD18B", danger="#FF9CAA", glow="#1B5E8B")
LIGHT_CRYSTAL = Theme(
    background="#EDF3FA", surface="#FFFFFF", elevated="#E5EEF9",
    text="#14263E", muted="#455D76", primary="#076E95",
    secondary="#6948AA", border="#C5D5E5", focus="#006A95",
    success="#147A5A", warning="#8A5700", danger="#AD2E47", glow="#D8EDFC")
SPACING = (4, 8, 12, 16, 24, 32, 48)
TYPOGRAPHY = {"caption": 12, "body": 14, "subtitle": 17, "heading": 25, "display": 32}
RADIUS = {"small": 8, "medium": 12, "large": 18}


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG 2.x contrast for opaque sRGB colors."""
    def luminance(value: str) -> float:
        channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        channels = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    hi, lo = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def as_qml_properties(theme: Theme) -> dict[str, str]:
    return dict(theme.__dict__)
