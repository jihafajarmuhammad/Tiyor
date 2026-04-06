import sys
import shutil
import random
from pathlib import Path
from tqdm import tqdm

def split_combined_dataset(
    combined_dir: str | Path,
    output_dir: str | Path,
    split_ratios: tuple[float, float, float] = (0.8, 0.1, 0.1),
    img_extensions: tuple[str, ...] = ('.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff', '.tif')
) -> None:
    """
    Reads from a single directory containing mixed images, labels, and classes.txt,
    pairs them up, and splits them into a structured YOLO dataset.
    """
    input_path = Path(combined_dir)
    out_path = Path(output_dir)

    if not input_path.exists() or not input_path.is_dir():
        print(f"Error: Combined directory '{input_path}' does not exist.")
        sys.exit(1)
        
    if sum(split_ratios) != 1.0:
        print("Error: split_ratios must sum exactly to 1.0 (e.g., 0.8, 0.1, 0.1)")
        sys.exit(1)

    print(f"Scanning '{input_path}' for images and labels...")
    
    # Gather images (using rglob in case you have subfolders)
    all_images = [
        p for p in input_path.rglob('*') 
        if p.is_file() and p.suffix.lower() in img_extensions
    ]

    # Pair images with their corresponding label files sitting right next to them
    paired_data = []
    for img_file in all_images:
        # Swaps the .jpg extension for .txt to find the label
        label_file = img_file.with_suffix('.txt') 
        
        if label_file.exists():
            paired_data.append((img_file, label_file))
        else:
            print(f"Warning: No label file found for {img_file.name}, skipping.")

    total_pairs = len(paired_data)
    if total_pairs == 0:
        print("No paired data found! Exiting.")
        sys.exit(1)

    print(f"Found {total_pairs} complete pairs. Shuffling and splitting...")
    random.seed(42) # Ensures reproducibility
    random.shuffle(paired_data)

    # Calculate split indices
    train_idx = int(total_pairs * split_ratios[0])
    val_idx = train_idx + int(total_pairs * split_ratios[1])

    splits = {
        'train': paired_data[:train_idx],
        'val': paired_data[train_idx:val_idx],
        'test': paired_data[val_idx:]
    }

    # Process Splits
    for split_name, pairs in splits.items():
        if not pairs:
            continue

        split_img_dir = out_path / split_name / 'images'
        split_lbl_dir = out_path / split_name / 'labels'
        split_img_dir.mkdir(parents=True, exist_ok=True)
        split_lbl_dir.mkdir(parents=True, exist_ok=True)

        for img_file, lbl_file in tqdm(pairs, desc=f"Building {split_name}"):
            shutil.copy2(img_file, split_img_dir / img_file.name)
            shutil.copy2(lbl_file, split_lbl_dir / lbl_file.name)

    # --- Handle classes.txt ---
    classes_file = input_path / "classes.txt"
    if classes_file.exists():
        print(f"\nFound 'classes.txt'. Ensuring compatibility...")
        # Copy to the root of the new dataset
        shutil.copy2(classes_file, out_path / "classes.txt")
        
        # Copy to the labels folders so labelImg never crashes when viewing the splits
        for split_name in splits.keys():
            if splits[split_name]:
                shutil.copy2(classes_file, out_path / split_name / 'labels' / "classes.txt")

if __name__ == "__main__":
    # --- CONFIGURATION ---
    
    # The folder where your images, labels, and classes.txt are currently mixed together
    COMBINED_DIR = "asd"
    
    # Where you want the final, split dataset to be built
    FINAL_YOLO_DATASET = "final"
    
    # Ratios (Train 80%, Val 10%, Test 10%)
    SPLIT_RATIOS = (0.8, 0.1, 0.1) 
    
    split_combined_dataset(
        combined_dir=COMBINED_DIR,
        output_dir=FINAL_YOLO_DATASET,
        split_ratios=SPLIT_RATIOS
    )
    
    print(f"\n✅ Dataset splitting complete! Final dataset located at: {Path(FINAL_YOLO_DATASET).absolute()}")