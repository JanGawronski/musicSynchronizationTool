#!/usr/bin/env python

from pathlib import Path
import yt_dlp
from yt_dlp.postprocessor.common import PostProcessor
from yt_dlp.utils import DownloadError
import shutil

def parse_attributes(text: str, attributes: list[str]) -> dict[str, str]:
    ans = {attr: [] for attr in attributes}
    current_attribute = None
    for line in text.splitlines():
        attribute_split = line.split(":", 1)
        if len(attribute_split) == 2:
            if attribute_split[0] in attributes:
                current_attribute = attribute_split[0]
                attribute_split.pop(0)
            else:
                attribute_split = [line]
        if current_attribute is not None:
            ans[current_attribute].append(attribute_split[0].strip())

    return {attr: "\n".join(l).strip() for attr, l in ans.items()}

class OverrideMetadata(PostProcessor):
    def __init__(self, downloader, supplied):
        super().__init__(downloader)
        self.supplied = supplied

    def run(self, info):
        title = self.supplied["Title"]
        author = self.supplied["Author"]
        description = self.supplied["Description"]
        source = self.supplied["Source"]

        info.update({
            "title": title,
            "fulltitle": title,
            "uploader": author,
            "artist": author,
            "creator": author,
            "description": description,
            "comment": source,
            "webpage_url": source,
            "original_url": source,
            "chapters": [],
        })

        for key in (
            "upload_date", "release_date", "timestamp", "genre", "album",
            "album_artist", "track", "track_number", "disc_number",
            "composer", "publisher", "series", "season_number",
            "episode_number", "language",
        ):
            info.pop(key, None)

        return [], info


def download_from_metadata(data, output_dir):
    source = data["Source"]
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "force_overwrites": True,
        "postprocessors": [
            {
                "key": "SponsorBlock",
                "categories": {"sponsor", "intro", "outro", "music_offtopic"},
                "when": "after_filter",
            },
            {
                "key": "ModifyChapters",
                "remove_sponsor_segments": {"sponsor", "intro", "outro", "music_offtopic"},
                "remove_chapters_patterns": [],
                "remove_ranges": [],
            },
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            },
            {
                "key": "FFmpegMetadata",
                "add_metadata": True,
                "add_chapters": True,
            },
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.add_post_processor(
            OverrideMetadata(ydl, data),
            when="pre_process",
        )
        
        return ydl.download([source]) == 0

def main():
    attributes = ["Source", "Title", "Author", "Description"]
    recipes_directory = Path("recipes")
    results_directory = Path("results")
    archive_directory = Path("archive")

    for recipe_dir in recipes_directory.iterdir():
        if not recipe_dir.is_dir():
            continue

        output_dir = results_directory / recipe_dir.name

        for recipe_file in recipe_dir.iterdir():
            if not recipe_file.is_file():
                continue

            archived_file = archive_directory / recipe_dir.name / recipe_file.name

            if archived_file.exists() and recipe_file.read_bytes() == archived_file.read_bytes():
                print(f"Skipping unchanged recipe: {recipe_file}")
                continue

            data = parse_attributes(
                recipe_file.read_text(encoding="utf-8"),
                attributes,
            )

            if not data["Source"]:
                print(f"Skipping {recipe_file}: missing Source")
                continue

            print(f"Downloading updated recipe: {recipe_file}")
            succeeded = download_from_metadata(data, output_dir)

            if succeeded:
                archived_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(recipe_file, archived_file)
                print(f"Archived: {archived_file}")
            else:
                print(f"Download failed; archive not updated: {recipe_file}")
            
if __name__ == "__main__":
    main()
