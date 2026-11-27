#!/usr/bin/env python3
"""Compile all Tachyon categories; publish only a complete successful snapshot."""
import argparse
import hashlib
import ipaddress
import json
import re
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

UPSTREAM = "https://github.com/Dushnilin/tachyon-lists.git"
RAW = "https://raw.githubusercontent.com/Dushnilin/tachyon-lists"
FIELDS = {"domain", "domain_suffix", "domain_keyword", "domain_regex", "ip_cidr"}

def fetch_json(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tachyon-mihomo"})
            with urllib.request.urlopen(req, timeout=120) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

def convert(source):
    if source.get("version") != 3 or not isinstance(source.get("rules"), list):
        raise ValueError("Expected sing-box v3 rule-set")
    result = {k: set() for k in ("domain", "ipcidr", "classical")}
    for rule in source["rules"]:
        if not isinstance(rule, dict) or not rule or rule.keys() - FIELDS:
            raise ValueError("Unsupported rule structure")
        for field, values in rule.items():
            if not isinstance(values, list):
                raise ValueError(f"Expected list: {field}")
            for value in values:
                if not isinstance(value, str) or not value or value != value.strip() or "\n" in value or "\r" in value:
                    raise ValueError(f"Invalid {field}: {value!r}")
                if field == "ip_cidr":
                    result["ipcidr"].add(str(ipaddress.ip_network(value, strict=False)))
                elif field in ("domain", "domain_suffix"):
                    if not re.fullmatch(r"[\w.-]+", value, re.ASCII) or value.startswith(".") or value.endswith("."):
                        raise ValueError(f"Unsupported domain syntax: {value!r}")
                    result["domain"].add(("+." if field == "domain_suffix" else "") + value.lower())
                else:
                    if field == "domain_keyword" and "," in value:
                        raise ValueError(f"Unsupported comma in domain keyword: {value!r}")
                    # Mihomo rejoins comma-separated DOMAIN-REGEX payloads.
                    prefix = "DOMAIN-KEYWORD" if field == "domain_keyword" else "DOMAIN-REGEX"
                    result["classical"].add(f"{prefix},{value}")
    if not any(result.values()):
        raise ValueError("Refusing to publish empty category")
    return {k: sorted(v) for k,v in result.items()}

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def validate(mihomo, out, providers):
    # Validate in small batches rather than loading all 155 categories at once.
    import shutil
    items = list(providers.items())
    for i in range(0, len(items), 10):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            local = {}
            for name, p in items[i:i+10]:
                filename = Path(p["path"]).name
                shutil.copyfile(out / filename, home / filename)
                local[name] = {"type":"file", "behavior":p["behavior"], "format":p["format"], "path":"./"+filename}
            config = {"mode":"rule", "rule-providers":local,
                      "rules":[f"RULE-SET,{name},DIRECT" for name in local]+["MATCH,DIRECT"]}
            dump(home / "config.yaml", config)
            subprocess.run([mihomo,"-t","-d",tmp,"-f",str(home/"config.yaml")],check=True)

def build(out, mihomo, ref, repo):
    base = f"{RAW}/{ref}/release"
    catalog = fetch_json(f"{base}/catalog.json")
    categories = catalog["lists"]
    ids = [e["id"] for e in categories]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Missing or duplicate category IDs")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Output directory must be empty")
    providers, entries = {}, {}
    for entry in categories:
        category = entry["id"]
        if not re.fullmatch(r"[a-z0-9_-]+", category):
            raise ValueError(f"Invalid category ID: {category}")
        data = convert(fetch_json(f"{base}/json/{category}.json"))
        entries[category] = {"title":entry.get("title"),"group":entry.get("group"),"recommended_action":entry.get("recommended_action"),"providers":{}}
        for behavior, lines in data.items():
            if not lines:
                continue
            name = f"{category}-{behavior}"
            fmt = "text" if behavior == "classical" else "mrs"
            filename = f"{name}.{'txt' if fmt == 'text' else 'mrs'}"
            target = out / filename
            if fmt == "text":
                target.write_text("\n".join(lines)+"\n",encoding="utf-8")
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    src = Path(tmp)/"input.txt"
                    src.write_text("\n".join(lines)+"\n",encoding="utf-8")
                    subprocess.run([mihomo,"convert-ruleset",behavior,"text",str(src),str(target)],check=True)
            if not target.is_file() or not target.stat().st_size:
                raise ValueError(f"Empty compiler output: {target}")
            providers[name] = {"type":"http","behavior":behavior,"format":fmt,"interval":21600,"proxy":"DIRECT",
                               "url":f"https://raw.githubusercontent.com/{repo}/generated/{filename}",
                               "path":f"./ruleset/tachyon/{filename}"}
            entries[category]["providers"][behavior] = {"rules":len(lines),"file":filename,"sha256":hashlib.sha256(target.read_bytes()).hexdigest()}
        print(category, {k:len(v) for k,v in data.items()},flush=True)
    dump(out/"providers.yaml",{"rule-providers":providers})
    dump(out/"manifest.json",{"upstream":UPSTREAM,"upstream_ref":ref,"total_categories":len(entries),"categories":entries})
    validate(mihomo,out,providers)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("dist"))
    p.add_argument("--mihomo",default="mihomo")
    p.add_argument("--repo",required=True)
    p.add_argument("--ref")
    a=p.parse_args()
    ref=a.ref or subprocess.check_output(["git","ls-remote",UPSTREAM,"refs/heads/main"],text=True).split()[0]
    if not re.fullmatch(r"[0-9a-f]{40}",ref):
        raise ValueError("Expected upstream commit SHA")
    build(a.out,a.mihomo,ref,a.repo)

if __name__=="__main__":
    main()
