import os

TRAIN_FOLDER = os.path.join("data", "train")
TEST_FOLDER = os.path.join("data", "test")
TRAIN_CSV = os.path.join("data", "train.csv")
TEST_CSV = os.path.join("data", "test.csv")

OUTPUT_FOLDER = "outputs"

# Model used for the live extraction path (ignored when running offline / cached)
MODEL_NAME = "claude-sonnet-4-6"

# Set to True to always use cached_responses.json even if ANTHROPIC_API_KEY is present
FORCE_OFFLINE = os.environ.get("FORCE_OFFLINE", "0") == "1"
