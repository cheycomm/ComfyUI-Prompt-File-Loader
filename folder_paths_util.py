"""Utility for registering prompt folder paths with ComfyUI."""

import folder_paths

FOLDER_NAME = "promptfileloader_prompts"


def add_folder_path_and_extensions(folder_name, full_folder_paths, extensions):
    """Register folder paths and file extensions with ComfyUI's folder_paths system."""
    for full_folder_path in full_folder_paths:
        folder_paths.add_model_folder_path(folder_name, full_folder_path)
    if folder_name in folder_paths.folder_names_and_paths:
        current_paths, current_extensions = folder_paths.folder_names_and_paths[folder_name]
        updated_extensions = current_extensions | extensions
        folder_paths.folder_names_and_paths[folder_name] = (current_paths, updated_extensions)
    else:
        folder_paths.folder_names_and_paths[folder_name] = (full_folder_paths, extensions)
