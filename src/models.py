"""The furniture models. Everything that offers a choice of model reads this list."""

from birdhouse_guide import BIRDHOUSE
from shoe_shelf import SHOE_SHELF
from tray import TRAY

MODELS = {model.key: model for model in (
    BIRDHOUSE,
    SHOE_SHELF,
    TRAY,
)}
