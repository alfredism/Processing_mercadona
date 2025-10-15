
import os
import shutil
from datetime import datetime

def copy_files_with_date_suffix(source_dir, dest_dir):
    """
    Copies all files from a source directory to a destination directory
    with a date suffix in the format YYYYMMDD.
    """
    if not os.path.exists(dest_dir):
        os.makedirs(dest_dir)

    today = datetime.now().strftime("%Y%m%d")

    for filename in os.listdir(source_dir):
        source_file = os.path.join(source_dir, filename)
        if os.path.isfile(source_file):
            base, extension = os.path.splitext(filename)
            new_filename = f"{base}_{today}{extension}"
            dest_file = os.path.join(dest_dir, new_filename)
            shutil.copy2(source_file, dest_file)
            print(f"Copied {source_file} to {dest_file}")

if __name__ == "__main__":
    # This is an example of how to use the function.
    # You should replace "output" with the actual path to the output directory
    # and "local_machine_path" with the path to the destination directory on your local machine.
    copy_files_with_date_suffix("output", "local_machine_path")
