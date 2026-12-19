#!/usr/bin/env python3
import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
import argparse

# --- Dependencies ---
# pip install GitPython pathspec tiktoken
import git
import pathspec
import tiktoken

# --- Configuration ---

LANGUAGE_MAP = {
    ".py": "python", ".js": "javascript", ".ts": "typescript", ".java": "java",
    ".c": "c", ".cpp": "cpp", ".h": "c", ".hpp": "cpp", ".cs": "csharp",
    ".go": "go", ".rs": "rust", ".rb": "ruby", ".php": "php", ".html": "html",
    ".css": "css", ".scss": "scss", ".json": "json", ".xml": "xml", ".yml": "yaml",
    ".yaml": "yaml", ".md": "markdown", ".sh": "shell", ".bash": "bash",
    ".ps1": "powershell", ".sql": "sql", ".r": "r", ".kt": "kotlin",
    ".swift": "swift", ".dart": "dart", ".vue": "vue", ".svelte": "svelte",
    ".toml": "toml", ".ini": "ini", ".cfg": "ini", ".txt": "text",
    "Dockerfile": "dockerfile",
    "Makefile": "makefile",
}

SEPARATOR = "=" * 50

# --- Helpers ---


BINARY_EXTENSIONS = {
    # Images
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".tiff", ".tif",
    ".heic", ".avif", ".psd", ".raw",
    # Audio
    ".mp3", ".wav", ".flac", ".ogg", ".aac", ".m4a", ".wma", ".opus",
    # Video
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpeg", ".mpg",
    # Archives & compressed
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar", ".zst", ".tgz",
    # Executables, libraries & bytecode
    ".exe", ".dll", ".so", ".dylib", ".bin", ".pyc", ".pyo", ".class", ".o", ".a", ".wasm",
    # Documents & fonts
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    # Data & databases
    ".db", ".sqlite", ".sqlite3", ".pkl", ".pickle", ".npy", ".npz", ".parquet", ".h5", ".hdf5",
}


def _is_binary_file(file_path: Path) -> bool:
  """Returns True if the file is a known binary/media type or contains null bytes."""
  if file_path.suffix.lower() in BINARY_EXTENSIONS:
    return True
  try:
    with file_path.open("rb") as f:
      chunk = f.read(8192)
    return b"\x00" in chunk
  except OSError:
    return True


def _get_language_identifier(file_path: Path) -> str:
  """Gets the Markdown language identifier for a file."""
  if file_path.name in LANGUAGE_MAP:
    return LANGUAGE_MAP[file_path.name]
  # Default to 'text' for unknown extensions to ensure proper code block formatting
  return LANGUAGE_MAP.get(file_path.suffix, "text")


def _format_file_content(file_path: Path, root_path: Path, verbose: bool = False) -> Optional[str]:
  """Reads a file and formats it with a header and fenced code block."""
  if _is_binary_file(file_path):
    if verbose:
      print(f"Skipping binary or unreadable file: {file_path}")
    return None
  try:
    content = file_path.read_text(encoding="utf-8")
    lang = _get_language_identifier(file_path)
    relative_path = file_path.relative_to(root_path)
    return (
        f"{SEPARATOR}\n"
        f"FILE: {relative_path.as_posix()}\n"
        f"{SEPARATOR}\n"
        f"```{lang}\n"
        f"{content}\n"
        f"```\n"
    )
  except (UnicodeDecodeError, OSError):
    if verbose:
      print(f"Skipping binary or unreadable file: {file_path}")
    return None


def _load_gitignore_patterns(root_path: Path) -> Optional[pathspec.PathSpec]:
  """Load ignore rules from .gitignore and .git/info/exclude if present."""
  patterns: List[str] = []
  gitignore_path = root_path / ".gitignore"
  exclude_path = root_path / ".git" / "info" / "exclude"

  if gitignore_path.is_file():
    patterns.extend(gitignore_path.read_text().splitlines())
  if exclude_path.is_file():
    patterns.extend(exclude_path.read_text().splitlines())

  if patterns:
    return pathspec.PathSpec.from_lines("gitwildmatch", patterns)
  return None


def _normalize_ignore_paths(root_path: Path, ignore_paths: Optional[List[str]]) -> set[str]:
  """Normalizes ignore paths to POSIX strings relative to root_path."""
  normalized: set[str] = set()
  if not ignore_paths:
    return normalized

  for raw_path in ignore_paths:
    p = Path(raw_path)
    if p.is_absolute():
      try:
        normalized.add(p.resolve().relative_to(root_path).as_posix())
        continue
      except ValueError:
        pass
    else:
      # Check if path is relative to CWD and inside root_path
      cwd_resolved = p.resolve()
      try:
        normalized.add(cwd_resolved.relative_to(root_path).as_posix())
        continue
      except ValueError:
        pass

    # Fallback: treat as relative to root_path
    cleaned = raw_path.strip("/")
    if cleaned:
      normalized.add(cleaned)

  return normalized


def _build_ascii_tree(
    root_path: Path,
    spec: Optional[pathspec.PathSpec],
    display_root: str,
    ignore_paths: Optional[set[str]] = None,
) -> str:
  """Builds a plain ASCII tree like the `tree` command."""
  lines: List[str] = []

  def walk(dir_path: Path, prefix: str = ""):
    entries: List[str] = []
    try:
      # Sort entries for consistent ordering
      entries = sorted(os.listdir(dir_path))
    except OSError:
      return

    filtered: List[str] = []
    for entry in entries:
      # Always ignore the .git directory
      if entry == ".git":
        continue

      path: Path = dir_path / entry
      rel_path_str = path.relative_to(root_path).as_posix()

      # Check against gitignore rules
      is_dir = path.is_dir()
      check_path = rel_path_str + '/' if is_dir else rel_path_str

      if spec and spec.match_file(check_path):
        continue
      filtered.append(entry)

    for i, entry in enumerate(filtered):
      connector = "└── " if i == len(filtered) - 1 else "├── "
      path: Path = dir_path / entry
      rel_path_str = path.relative_to(root_path).as_posix()
      lines.append(f"{prefix}{connector}{entry}")
      if path.is_dir() and not (ignore_paths and rel_path_str in ignore_paths):
        extension = "    " if i == len(filtered) - 1 else "│   "
        walk(path, prefix + extension)

  lines.append(f"{display_root}/")
  walk(root_path)
  return "\n".join(lines)


def _process_directory(
    root_path: Path,
    display_root: str,
    verbose: bool = False,
    ignore_paths: Optional[List[str]] = None,
) -> Tuple[str, str]:
  """Walks a directory, generates a file tree, and formats file contents."""
  spec = _load_gitignore_patterns(root_path)
  normalized_ignores = _normalize_ignore_paths(root_path, ignore_paths)
  tree_str = _build_ascii_tree(root_path, spec, display_root, normalized_ignores)

  content_blocks: List[str] = []
  for dirpath, dirnames, filenames in os.walk(root_path):
    if ".git" in dirpath.split(os.sep):
      continue

    current_path = Path(dirpath)
    rel_dir = current_path.relative_to(root_path).as_posix()
    if rel_dir in normalized_ignores:
      dirnames[:] = []
      continue

    # Prune ignored subdirectories so os.walk doesn't descend into them
    dirnames[:] = [
        d for d in dirnames
        if (current_path / d).relative_to(root_path).as_posix() not in normalized_ignores
    ]

    for filename in filenames:
      file_path = current_path / filename
      rel_path = file_path.relative_to(root_path)
      if rel_path.as_posix() in normalized_ignores:
        continue
      if spec and spec.match_file(str(rel_path)):
        continue
      formatted_content = _format_file_content(file_path, root_path, verbose)
      if formatted_content:
        content_blocks.append(formatted_content)

  return tree_str, "\n".join(content_blocks)


def _get_contextual_display_path(path: Path) -> str:
  """Gets a path for display, including the git root directory name."""
  try:
    # Find the top-level directory of the Git repository
    repo = git.Repo(path, search_parent_directories=True)
    git_root_dir = repo.working_tree_dir
    if git_root_dir is None:
      raise git.InvalidGitRepositoryError("No working tree directory found.")
    git_root = Path(str(git_root_dir))

    # Calculate the path of the input directory relative to the Git root
    relative_to_git_root = path.relative_to(git_root)

    if str(relative_to_git_root) == '.':
      # If the input path is the Git root itself, just use its name
      return git_root.name
    else:
      # Otherwise, join the root's name with the relative path
      return f"{git_root.name}/{relative_to_git_root.as_posix()}"

  except git.InvalidGitRepositoryError:
    # If not in a git repo, fall back to the input directory's name
    return path.name


def _count_tokens(text: str) -> int:
  """Counts tokens using tiktoken if available, otherwise uses a heuristic."""
  encoding = tiktoken.get_encoding("cl100k_base")
  num_tokens = len(encoding.encode(text))
  return num_tokens


def ingest(source: str, verbose: bool = False, ignore_paths: Optional[List[str]] = None) -> str:
  """Ingests a Git repository from a URL or local path into a single Markdown string."""
  is_url = source.startswith("http") or source.startswith("git@")

  if is_url:
    temp_dir = tempfile.mkdtemp(prefix="gitingest_")
    print(f"Cloning {source} into {temp_dir}...")
    try:
      git.Repo.clone_from(source, temp_dir, depth=1)
      repo_path = Path(temp_dir)
      # For URLs, the repo name is the last part of the URL, without .git
      repo_name = Path(source).stem
      tree, content = _process_directory(repo_path, repo_name, verbose, ignore_paths)
    finally:
      shutil.rmtree(temp_dir)
  else:
    repo_path = Path(source).resolve()
    if not repo_path.is_dir():
      raise ValueError(
          f"Local path not found or not a directory: {source}")
    print(f"Processing local directory: {repo_path}...")
    display_path = _get_contextual_display_path(repo_path)
    tree, content = _process_directory(repo_path, display_path, verbose, ignore_paths)

  return (
      f"Directory structure:\n{tree}\n\n"
      f"File contents:\n\n{content}"
  )


# --- CLI Entry Point ---

def main():
  parser = argparse.ArgumentParser(
      description="LLMIngest: Export a repo's structure and contents into a single Markdown file for LLM context.",
      formatter_class=argparse.RawTextHelpFormatter
  )
  parser.add_argument(
      "source", help="Git repository URL or local path to ingest.")
  parser.add_argument(
      "-o", "--output", default=None,
      help="Output markdown file (default: ~/Downloads/digest-<name>.md)"
  )
  parser.add_argument(
      "--no-tree", action="store_true",
      help="Skip printing the directory tree in the digest."
  )
  parser.add_argument(
      "-I", "--ignore", action="append", default=[],
      help="Path to ignore (lists the path in the tree without its contents, and excludes its files from the digest). Can be used multiple times."
  )
  parser.add_argument(
      "-v", "--verbose", action="store_true",
      help="Enable verbose logging."
  )
  args = parser.parse_args()

  try:
    digest = ingest(args.source, verbose=args.verbose, ignore_paths=args.ignore)
    if args.no_tree:
      digest = "\n".join(digest.split("\n\n", 1)[1:])

    if args.output:
      output_path = Path(args.output).expanduser()
    else:
      is_url = args.source.startswith("http") or args.source.startswith("git@")
      target_name = Path(args.source).stem if is_url else Path(args.source).resolve().name
      output_path = Path.home() / "Downloads" / f"digest-{target_name}.md"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
      f.write(digest)
    print(f"\nDigest successfully saved to {output_path}")

    # Count tokens of the final output
    token_count = _count_tokens(digest)
    summary_line = f"Approximate token count: {token_count:,}"

    # Print the final summary to the console
    print(summary_line)

  except Exception as e:
    parser.error(str(e))


if __name__ == "__main__":
  main()
