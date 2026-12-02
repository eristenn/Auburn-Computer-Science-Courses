"""
BERT Text Classification

This script loads an EXISTING fine-tuned BERT sequence-classification
model and uses it to classify text.

Expected model directory:

fine_tuned_bert/
├── config.json
├── model.safetensors  (or pytorch_model.bin)
├── tokenizer_config.json
├── special_tokens_map.json
├── tokenizer.json     (if applicable)
└── vocab.txt          (for BERT models)
"""

from pathlib import Path
import sys

# -------------------------------------------------------------------
# Dependency check
# -------------------------------------------------------------------

try:
    import torch
except ImportError:
    print("ERROR: PyTorch is not installed.")
    print("Install it with:")
    print("    pip install torch")
    sys.exit(1)

try:
    from transformers import (
        AutoTokenizer,
        AutoModelForSequenceClassification,
    )
except ImportError:
    print("ERROR: Transformers is not installed.")
    print("Install it with:")
    print("    pip install transformers")
    sys.exit(1)


# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

# IMPORTANT:
# This must point to the ACTUAL directory containing your
# fine-tuned model files.
MODEL_PATH = Path("./fine_tuned_bert")


# -------------------------------------------------------------------
# Validate model directory
# -------------------------------------------------------------------

def validate_model_directory(model_path: Path) -> None:
    """Verify that a local fine-tuned model exists."""

    if not model_path.exists():
        print()
        print("ERROR: Fine-tuned model directory was not found.")
        print()
        print(f"Expected location:")
        print(f"    {model_path.resolve()}")
        print()
        print("Create/train the model first, or change MODEL_PATH")
        print("to the directory containing your fine-tuned model.")
        print()
        sys.exit(1)

    if not model_path.is_dir():
        print()
        print(f"ERROR: MODEL_PATH is not a directory:")
        print(f"    {model_path.resolve()}")
        print()
        sys.exit(1)

    config_file = model_path / "config.json"

    if not config_file.exists():
        print()
        print("ERROR: config.json was not found.")
        print()
        print(f"Model directory:")
        print(f"    {model_path.resolve()}")
        print()
        print("This does not appear to be a valid Hugging Face")
        print("fine-tuned model directory.")
        print()
        sys.exit(1)

    model_files = [
        model_path / "model.safetensors",
        model_path / "pytorch_model.bin",
    ]

    if not any(file.exists() for file in model_files):
        print()
        print("ERROR: No model weights were found.")
        print()
        print("Expected one of:")
        print("    model.safetensors")
        print("    pytorch_model.bin")
        print()
        print(f"Model directory:")
        print(f"    {model_path.resolve()}")
        print()
        sys.exit(1)


# -------------------------------------------------------------------
# Load model
# -------------------------------------------------------------------

def load_model(model_path: Path):
    """Load tokenizer and fine-tuned BERT model."""

    validate_model_directory(model_path)

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print(f"Using device: {device}")
    print(f"Loading model from: {model_path.resolve()}")

    try:
        tokenizer = AutoTokenizer.from_pretrained(
            str(model_path),
            local_files_only=True,
        )

        model = AutoModelForSequenceClassification.from_pretrained(
            str(model_path),
            local_files_only=True,
        )

    except Exception as error:
        print()
        print("ERROR: Failed to load the fine-tuned model.")
        print()
        print(error)
        print()
        sys.exit(1)

    model.to(device)
    model.eval()

    return tokenizer, model, device


# -------------------------------------------------------------------
# Classification
# -------------------------------------------------------------------

def classify(
    text: str,
    tokenizer,
    model,
    device,
):
    """Classify a single piece of text."""

    if not text.strip():
        raise ValueError("Text cannot be empty.")

    encoded = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512,
    )

    encoded = {
        key: value.to(device)
        for key, value in encoded.items()
    }

    with torch.no_grad():
        output = model(**encoded)

    probabilities = torch.softmax(
        output.logits,
        dim=-1,
    )[0]

    predicted_class = torch.argmax(
        probabilities
    ).item()

    confidence = probabilities[
        predicted_class
    ].item()

    # Prefer labels stored in the model configuration.
    label = model.config.id2label.get(
        predicted_class,
        f"LABEL_{predicted_class}",
    )

    return {
        "label": label,
        "class_id": predicted_class,
        "confidence": confidence,
        "probabilities": probabilities.cpu().tolist(),
    }


# -------------------------------------------------------------------
# Display results
# -------------------------------------------------------------------

def display_result(result):
    """Print classification results."""

    print()
    print("=" * 50)
    print("CLASSIFICATION RESULT")
    print("=" * 50)

    print(f"Label:       {result['label']}")
    print(f"Class ID:    {result['class_id']}")
    print(f"Confidence:  {result['confidence']:.2%}")

    print()
    print("Class probabilities:")

    for class_id, probability in enumerate(
        result["probabilities"]
    ):
        print(
            f"  {class_id}: {probability:.2%}"
        )

    print("=" * 50)


# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():

    tokenizer, model, device = load_model(
        MODEL_PATH
    )

    print()
    print("BERT Text Classifier")
    print("=" * 50)
    print("Enter text to classify.")
    print("Type 'exit' to quit.")

    while True:

        try:
            text = input("\nText: ")

        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if text.lower().strip() == "exit":
            print("Exiting.")
            break

        if not text.strip():
            print("Please enter some text.")
            continue

        try:
            result = classify(
                text,
                tokenizer,
                model,
                device,
            )

            display_result(result)

        except Exception as error:
            print()
            print("ERROR: Classification failed.")
            print(error)


if __name__ == "__main__":
    main()
