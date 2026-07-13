import sys
import struct
import argparse
import os
from pathlib import Path
import shutil
from Crypto.Cipher import Blowfish
import lz4.block

KEY = b'41ed0e5e7e15583157b570bf68345235'

def swap32(data):
    """Byte-swap every 32-bit word in a byte array to simulate Little-Endian Blowfish."""
    res = bytearray(data)
    if len(res) % 4 != 0:
        res.extend(b'\x00' * (4 - (len(res) % 4)))
    for i in range(0, len(res), 4):
        res[i:i+4] = res[i:i+4][::-1]
    return bytes(res)

def decrypt(data):
    if len(data) < 8:
        raise ValueError("File too short")

    v22 = struct.unpack('<I', data[:4])[0]
    
    if (len(data) - 4) % 8 != 0:
        raise ValueError("Data must be aligned to block boundary in ECB mode")

    encrypted_data = data[4:]
    cipher = Blowfish.new(KEY, Blowfish.MODE_ECB)
    swapped_cipher = swap32(encrypted_data)
    decrypted_swapped = cipher.decrypt(swapped_cipher)
    decrypted_data = swap32(decrypted_swapped)
    
    v3_1 = struct.unpack('<I', decrypted_data[:4])[0]
    v6 = v3_1 + 4
    
    if v6 > len(decrypted_data):
        raise ValueError("Invalid metadata length in decrypted data")
        
    lz4_offset = v6
    lz4_size = v22 - v6
    
    if lz4_size <= 0 or lz4_offset + lz4_size > len(decrypted_data):
        raise ValueError("Invalid LZ4 size calculation")
        
    lz4_blob = decrypted_data[lz4_offset : lz4_offset + lz4_size]
    uncompressed_size = struct.unpack('<I', lz4_blob[:4])[0]
    
    if uncompressed_size == 0:
        return b""
        
    uncompressed_data = lz4.block.decompress(lz4_blob[4:], uncompressed_size=uncompressed_size)
    return uncompressed_data

def encrypt(data, metadata_string=b"../jsb"):
    lz4_blob = lz4.block.compress(data, store_size=True)
    metadata_len = 68
    padded_metadata = metadata_string.ljust(metadata_len, b'\x00')
    header = struct.pack('<I', metadata_len) + padded_metadata
    payload = header + lz4_blob
    v22 = len(payload)
    
    padding_len = (8 - (len(payload) % 8)) % 8
    payload_padded = payload + (b'\x00' * padding_len)
    
    cipher = Blowfish.new(KEY, Blowfish.MODE_ECB)
    swapped_payload = swap32(payload_padded)
    encrypted_swapped = cipher.encrypt(swapped_payload)
    encrypted_data = swap32(encrypted_swapped)
    
    final_file = struct.pack('<I', v22) + encrypted_data
    return final_file

def get_decrypted_extension(ext):
    ext = ext.lower()
    if ext.endswith('e'):
        return ext[:-1]
    return ext

def get_encrypted_extension(ext):
    ext = ext.lower()
    if not ext.endswith('e'):
        return ext + 'e'
    return ext

def process_directory(mode, input_dir, output_dir):
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    if not input_path.is_dir():
        print(f"Error: Input directory '{input_dir}' does not exist.")
        return

    output_path.mkdir(parents=True, exist_ok=True)
    
    success_count = 0
    fail_count = 0
    copy_count = 0

    print(f"[*] Starting bulk {mode}ion...")
    print(f"[*] Input Directory : {input_path.resolve()}")
    print(f"[*] Output Directory: {output_path.resolve()}\n")

    for file_path in input_path.rglob('*'):
        if file_path.is_file():
            rel_path = file_path.relative_to(input_path)
            
            # SADECE Javascript ve JSON bazli kod dosyalari hedeflenir.
            # .lzas (Doku paketleri) ve diger medya dosyalari Blowfish kullanmaz, bu yuzden kopyalanir.
            ext = file_path.suffix.lower()
            if mode == 'decrypt':
                is_target = ext in ['.jse', '.jsone']
                new_ext = get_decrypted_extension(ext) if is_target else ext
            else:
                is_target = ext in ['.js', '.json']
                new_ext = get_encrypted_extension(ext) if is_target else ext
                
            out_file_path = output_path / rel_path.with_suffix(new_ext)
            out_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            if not is_target:
                try:
                    shutil.copy2(file_path, out_file_path)
                    copy_count += 1
                except Exception as e:
                    print(f"[FAILED COPY] {rel_path}: {e}")
                    fail_count += 1
                continue
            
            try:
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                
                if mode == 'decrypt':
                    result_data = decrypt(file_data)
                else:
                    result_data = encrypt(file_data)
                    
                with open(out_file_path, 'wb') as f:
                    f.write(result_data)
                    
                print(f"[SUCCESS] {rel_path} -> {out_file_path.name}")
                success_count += 1
            except Exception as e:
                print(f"[FAILED]  {rel_path}: {e}")
                try:
                    shutil.copy2(file_path, output_path / rel_path)
                    print(f"[COPIED AS FALLBACK] {rel_path}")
                    fail_count += 1
                except:
                    pass

    print("\n[*] Operation Completed!")
    print(f"[*] Successfully processed (encrypted/decrypted): {success_count} files")
    print(f"[*] Copied without changes (images/raw files) : {copy_count} files")
    print(f"[*] Failed to process                           : {fail_count} files")


def main():
    parser = argparse.ArgumentParser(description="AFK Arena Cocos2d-x Bulk Encrypt/Decrypt Tool")
    parser.add_argument("mode", choices=["decrypt", "encrypt"], help="Action to perform (decrypt or encrypt)")
    parser.add_argument("input", help="Input directory")
    parser.add_argument("output", help="Output directory")
    
    args = parser.parse_args()
    process_directory(args.mode, args.input, args.output)

if __name__ == '__main__':
    main()
