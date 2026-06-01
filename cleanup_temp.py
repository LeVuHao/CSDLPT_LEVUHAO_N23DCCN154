import os
import sys
sys.stdout.reconfigure(encoding='utf-8')

base = r'D:\CSDL_N23DCCN154'
count = 0

# Delete temp files
for f in os.listdir(base):
    if f.startswith('~$') and f.endswith('.docx'):
        path = os.path.join(base, f)
        os.remove(path)
        count += 1

print(f'Deleted {count} temp docx files')

# Show final structure
print('\n=== CLEAN STRUCTURE ===')
for f in sorted(os.listdir(base)):
    if not f.startswith('~$') and not f.endswith('.docx'):
        print(f'  [DIR/FILE] {f}')

print('\n=== REMAINING DOCX ===')
for f in sorted(os.listdir(base)):
    if f.endswith('.docx'):
        size = os.path.getsize(os.path.join(base, f))
        print(f'  {f} ({size:,} bytes)')
