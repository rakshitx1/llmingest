# LLMIngest

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) [![Python: 3.7+](https://img.shields.io/badge/python-3.7%2B-blue.svg)](https://www.python.org/)

**LLMIngest** is a command-line utility that ingests a Git repository and formats its entire structure and contents into a single Markdown file. This makes it easy to generate **context-rich prompts for LLMs** like GPT, Claude, Gemini, or Llama.

The script respects `.gitignore` rules, keeping your context clean and free of unnecessary files or artifacts.

---

## Key Features

*   **LLM-Ready Context:** Generates a single-file output ready for LLM prompts.
*   **Local & Remote Repos:** Works with both local paths and remote Git URLs.
*   **Smart Ignoring:** Respects `.gitignore` and `.git/info/exclude` rules.
*   **Directory Tree:** Includes a `tree`-like view by default for easy navigation.
*   **Relative Paths:** Shows paths relative to the repository root, preserving structure.

---

## Quick Start

You can try LLMIngest immediately after cloning without the full installation:

```sh
# Ingest the current directory and generate context.md
python3 llmingest.py . -o context.md
```

---

## Installation & Setup

### Using `pipx` (Recommended)

```sh
git clone https://github.com/rakshitx1/llmingest.git ~/tools/llmingest
cd ~/tools/llmingest
pipx install .
```

For active development (editable mode, so local changes apply immediately without reinstalling):
```sh
pipx install -e . --force
```

### Manual Setup

1. **Clone the repository and install dependencies:**
   ```sh
   mkdir -p ~/tools
   git clone https://github.com/rakshitx1/llmingest.git ~/tools/llmingest
   cd ~/tools/llmingest
   pip3 install -r requirements.txt
   ```

2. **Make the script executable and optionally rename it:**
   ```sh
   chmod +x llmingest.py
   mv llmingest.py llmingest
   ```

3. **Add to your PATH** (`~/.bashrc` or `~/.zshrc`):
   ```sh
   export PATH="$HOME/tools/llmingest:$PATH"
   ```

4. **Reload your shell:**
   ```sh
   source ~/.zshrc  # or source ~/.bashrc
   ```

You can now run `llmingest` from any directory.

---

## Usage

```sh
llmingest <source> [options]
```

### Examples

*   **Ingest a remote GitHub repo:**
    ```sh
    llmingest https://github.com/someuser/some-repo.git
    ```

*   **Ingest a local project to a Markdown file:**
    ```sh
    llmingest /path/to/my/project -o context.md
    ```

*   **Ingest the current directory:**
    ```sh
    llmingest .
    ```

*   **Ingest content only (skip directory tree):**
    ```sh
    llmingest . --no-tree
    ```

*   **Ignore specific paths (lists them in the tree without their contents):**
    ```sh
    llmingest . -I tests -I docs/generated
    ```

---

### Command-line Options

| Option          | Description                                 |
| --------------- | ------------------------------------------- |
| `source`        | (Required) Git repository URL or local path |
| `-o, --output`  | Output file name (default: `digest.md`)     |
| `-I, --ignore`  | Path to ignore (lists in tree, skips contents; repeatable) |
| `--no-tree`     | Skip printing the directory tree            |
| `-v, --verbose` | Enable verbose logging                      |
| `-h, --help`    | Show help message                           |

---

## License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.
