"""Build a secret-free OTA payload, restoring the private config even on failure."""
import argparse, hashlib, json, re, shutil, subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--version',required=True)
 p.add_argument('--pio',default='pio')
 p.add_argument('--output',type=Path,required=True)
 args=p.parse_args()
 if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',args.version):p.error('use x.y.z version')
 root=Path(__file__).resolve().parents[1]
 config=root/'firmware/include/config.h'
 original=config.read_text()
 secrets=[]; safe=original
 for key in ('WIFI_SSID','WIFI_PASSWORD','LAN_PASSWORD','DIRECT_RELAY_PASSWORD'):
  pattern=rf'(constexpr char {key}\[\] = )("(?:[^"\\]|\\.)*");'
  match=re.search(pattern,safe)
  if not match:raise ValueError('unexpected config declaration: '+key)
  secrets.append(json.loads(match[2]).encode())
  safe=re.sub(pattern,rf'\g<1>"";',safe)
 safe=re.sub(r'#define FW_VERSION "[^"]+"',f'#define FW_VERSION "{args.version}"',safe)
 safe=safe.replace('constexpr bool ALLOW_OTA = false;','constexpr bool ALLOW_OTA = true;')
 args.output.mkdir(parents=True,exist_ok=True)
 try:
  config.write_text(safe)
  subprocess.run([args.pio,'run','-d',str(root/'firmware'),'-e','room'],check=True)
  image=(root/'firmware/.pio/build/room/firmware.bin').read_bytes()
  if any(secret and secret in image for secret in secrets):raise RuntimeError('configured secret found in image')
  target=args.output/f'SmartRoom-room-{args.version}.bin';target.write_bytes(image)
  meta={'title':'SmartRoom-room','version':args.version,'size':len(image),'sha256':hashlib.sha256(image).hexdigest(),'embeddedConfiguredSecrets':False,'requiresProvisionedNvs':True}
  target.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
  print(json.dumps(meta,indent=2))
 finally:
  config.write_text(original)
if __name__=='__main__':main()
