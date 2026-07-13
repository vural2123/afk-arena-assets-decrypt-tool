# AFK Arena - Encryption and Decryption System (Crypto Tool)

This tool (`afk_arena.py`) is designed to decrypt the encrypted scripts and asset files of the AFK Arena (Cocos2d-x) game, allow you to modify them, and repack them into the original format that the game engine can read.

## System Features

- **Algorithm:** Blowfish (ECB Mode) + LZ4 Compression
- **Blowfish Key:** `41ed0e5e7e15583157b570bf68345235`
- **Special Case (Little Endian):** Since the game engine reads the Blowfish encryption blocks natively in Little Endian format on ARM devices, this script applies a byte-swap to the 32-bit blocks before and after the Blowfish process to ensure standard compatibility (such as PyCryptodome's Big Endian default).
- **Safe Fallback:** Non-target files such as images (`.png`), audio, and other media files that are not `.jse` or `.jsone` extensions, as well as damaged encrypted files, bypass the decryption process and are **copied directly to the destination folder exactly as they are**. This prevents any data loss or corruption for non-encrypted assets.

## Requirements

Python must be installed on your system. To install the required libraries:
```bash
pip install pycryptodome lz4
```

## Usage Instructions

The tool is designed to process **entire directories** including their subdirectories, rather than individual files.

### 1. Decrypting Files
To decrypt the original encrypted files into editable `.js` and `.json` formats:
```cmd
python afk_arena.py decrypt extraAsset extraAssetDecrypted
```
*(Unencrypted files, textures, and images will be copied directly to the `extraAssetDecrypted` folder safely.)*

### 2. Repacking / Encrypting Files
To repack your modified open files back into the original `.jse` and `.jsone` formats that the game can read:
```cmd
python afk_arena.py encrypt extraAssetDecrypted extraAssetEncrypted
```
*(Once completed, you can move the contents of the `extraAssetEncrypted` folder back into the game!)*
