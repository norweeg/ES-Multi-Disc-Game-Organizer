from argparse import ArgumentParser
from operator import methodcaller, attrgetter
from pathlib import Path
from shutil import move
from re import compile, IGNORECASE

from toolz import compose_left, first, groupby
from toolz.curried.operator import contains

# Extensions typically used for rom files of disc-based games. This is not an exhaustive list, but it should cover most cases.
ROM_FILE_EXTS = (".cso", ".chd", ".zip", ".iso")

# This regex expects ROM files named in the format "Game Name (disc 1).ext" or "Game Name (disk 1 of 2).ext". The regex is case-insensitive.
# The game name is captured in group 1, which is used to create the playlist and subdirectory and m3u playlist names.
DISC_REGEX = compile(r"(.+) \(dis[ck] \d+( of \d+)?\)$", IGNORECASE)

# filter predicates for identifying rom files
is_romfile = compose_left(
    attrgetter("suffix"), methodcaller("lower"), contains(ROM_FILE_EXTS)
)

# filter predicate for identifying multi-disc games
is_multidisc = compose_left(attrgetter("stem"), DISC_REGEX.match)


def organize_multidisc_games(folder: Path) -> None:
    # Get all the rom files in the folder, filter for multi-disc games, and group them by game name
    rom_files = filter(is_romfile, folder.glob("*"))
    multi_disc_games = filter(is_multidisc, rom_files)

    games = groupby(
        compose_left(attrgetter("stem"), DISC_REGEX.match, methodcaller("group", 1)),
        multi_disc_games,
    )

    # Create a playlist for each multi-disc game and move the disc files into a subdirectory
    for game, discs in games.items():
        first_file = first(discs)
        playlist_path = first_file.parent / f"{game}.m3u"
        discs_path = first_file.parent / game
        discs_path.mkdir(exist_ok=True)

        # noload.txt tells ES to ignore this directory for scanning, so we don't get duplicate entries in the gamelist.xml
        (discs_path / "noload.txt").touch(exist_ok=True)

        with open(playlist_path, "w") as playlist:
            for file in sorted(discs, key=attrgetter("name")):
                playlist.write(f"{game}/{file.name}\n")
                move(file, discs_path / file.name)


def main() -> None:
    parser = ArgumentParser(description="create playlists for multdisc games")
    parser.add_argument("folder", type=Path)

    args = parser.parse_args()
    organize_multidisc_games(args.folder)


if __name__ == "__main__":
    main()
