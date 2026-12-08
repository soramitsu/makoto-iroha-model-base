"""Compare frozen Unicode StatePath text and complete Norito frames to the original Rust parser."""
import argparse
from pathlib import Path
import random
import re
import struct
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent


def corpus():
    rows=[]
    def add(text, mutation=0):
        rows.append((text.encode() if isinstance(text,str) else text,mutation))
    for text in ["balance","map/00","账户/积分","が","か\u3099","Å","Å","Ω","Ω","각","각",
                 "a\u0323\u0301","á\u0323","q\u0301\u0323","q\u0323\u0301","😀","a/b/c",""]:
        add(text)
    for cp in [0,1,9,10,31,32,35,36,64,127,128,159,160,0x061c,0x1680,*range(0x2000,0x2010),
               *range(0x2028,0x2030),0x205f,*range(0x2066,0x206a),0x3000]:
        add("u"+chr(cp)+"v")
    for data in [b"\x80",b"\xc0\x80",b"\xed\xa0\x80",b"\xf4\x90\x80\x80",b"\xe2\x82",b"a\xff"]:
        add(data)
    for n in [1,127,128,255,1024,16383,16384,16385]:
        add("a"*n)
    for value in ["a","é","가","정상","a"*128]:
        for kind in range(1,8):
            add(value,kind)
    add("a"+"\u0303"*450+"\u0323")
    add("z"+"\u0323"*400+"\u0304"*400)
    add("a"+"\u035d"*8000)
    core=len(rows)
    source=(HERE.parent.parent/"src/nfc_profile.mkt").read_text()
    def table(name):
        body=re.search(r"const "+name+r":.*?=\s*\[(.*?)\];",source,re.S).group(1)
        return list(map(int,re.findall(r"\d+",body)))
    keys=table("DECOMP_KEY"); spans=table("DECOMP_SPAN"); values=table("DECOMP_VALUE")
    for cp,span in zip(keys,spans,strict=True):
        n=span%8; start=span//8
        raw="".join(map(chr,values[start:start+n]))
        add(chr(cp));add(raw);add(chr(cp)+"\u0323");add("q"+raw+"\u0301")
    for first,last in zip(table("CLASS_START"),table("CLASS_END"),strict=True):
        for cp in {first,last}:
            add("x"+chr(cp)+"\u0301")
    for cp in range(0xac00,0xd7a4,37):
        add(chr(cp));offset=cp-0xac00
        add(chr(0x1100+offset//588)+chr(0x1161+(offset%588)//28)+(chr(0x11a7+offset%28) if offset%28 else ""))
    rng=random.Random(415)
    marks=table("CLASS_START")+list(range(0x1100,0x1114))+list(range(0x1161,0x1176))
    for _ in range(400):
        add(chr(rng.choice(keys))+"".join(chr(rng.choice(marks)) for _ in range(rng.randrange(1,7))))
    return rows,core


def raw(rows):
    return struct.pack("<I",len(rows))+b"".join(struct.pack("<II",len(text),change)+text for text,change in rows)


def run(command, rows, oracle):
    expected=subprocess.check_output([oracle],input=raw(rows))
    process=subprocess.run(command,input=expected,capture_output=True)
    if process.returncode == 0:
        return
    if len(rows)>1 and b"more than 10000000 execution steps" in process.stderr:
        cut=len(rows)//2
        run(command,rows[:cut],oracle);run(command,rows[cut:],oracle);return
    if process.stdout.strip().isdigit():
        i=int(process.stdout.strip())
        raise ValueError((command,i,rows[i][0][:64].hex(),len(rows[i][0]),rows[i][1]))
    raise RuntimeError(process.stderr.decode())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kamotsu",type=Path,required=True)
    parser.add_argument("--model-rlib",type=Path,required=True)
    parser.add_argument("--abi-rlib",type=Path,required=True)
    args=parser.parse_args()
    k=args.kamotsu.resolve();model=args.model_rlib.resolve(strict=True);abi=args.abi_rlib.resolve(strict=True)
    rows,core=corpus()
    with tempfile.TemporaryDirectory(prefix="state-path-") as tmp:
        oracle=Path(tmp)/"oracle"
        subprocess.run(["rustc","--edition=2024","-L",f"dependency={model.parent}","--extern",f"iroha_model_base={model}","--extern",f"ivm_abi={abi}",HERE/"reference.rs","-o",oracle],check=True)
        subprocess.run([k,"--package",HERE,"build"],check=True)
        names=rows[:core]+[(b"a"*256,0),("é".encode()*128,0)]
        name_originals=subprocess.check_output([oracle,"--names"],input=raw(names))
        subprocess.run([HERE/"target/debug/state_path_cases"],input=name_originals,check=True)
        print(f"{len(names)} original Rust Name frames matched checked native.",flush=True)
        sweep=subprocess.check_output([oracle,"--scalars"])
        subprocess.run([HERE/"target/debug/state_path_cases"],input=sweep,check=True)
        print("All 1,114,112 code-point positions matched the stock StatePath parser on checked native.",flush=True)
        for start in range(0,len(rows),256):
            run([HERE/"target/debug/state_path_cases"],rows[start:start+256],oracle)
        print(f"{len(rows)} original Rust StatePath/ABI text and wire decisions matched checked native.",flush=True)
        # The default interpreter budget is per process; the scheme includes all
        # mutation families and samples from every part of the frozen table corpus.
        replay=[row for i,row in enumerate(rows) if len(row[0])<=512 and (i<core or i%193==0)]
        for start in range(0,len(replay),16):
            run([k,"--package",HERE,"run"],replay[start:start+16],oracle)
        print(f"{len(replay)} original text and wire decisions matched the interpreter.",flush=True)
if __name__=="__main__":
    main()
