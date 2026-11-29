"""Offline exact source-reference audit; no network, imports or code execution."""
import ast
import json
import posixpath
import re
from scripts.knowledge_graph_federation import project_json_paths, project_python_imports

def diff_inventory(old,new):
    return {"added":sorted(new.keys()-old.keys()),"changed":sorted(k for k in old.keys()&new.keys() if old[k]!=new[k]),"removed":sorted(old.keys()-new.keys()),"unchanged":sorted(k for k in old.keys()&new.keys() if old[k]==new[k])}

def js_refs(text,path,files):
    # Deliberately restricted to single-line static import/export statements.
    # No inferred calls, template literals, require, or multiline imports.
    out=[]
    in_block=False
    for i,line in enumerate(text.splitlines(),1):
        line=line.strip()
        if in_block:
            if "*/" in line:
                in_block=False
            continue
        if line.startswith("/*"):
            in_block="*/" not in line
            continue
        if line.startswith("//"):
            continue
        m=re.match(r"""^(?:import\s+(?:[^'";]*?\s+from\s+)?|export\s+[^'";]*?\s+from\s+)['"](\.{1,2}/[A-Za-z0-9_./@-]+)['"](?:\s*;|\s*$)""",line)
        if not m:
            continue
        target=posixpath.normpath(posixpath.join(posixpath.dirname(path),m.group(1)))
        if target.startswith("../") or target==path:
            continue
        options=[target] if posixpath.splitext(target)[1] else [target+x for x in (".js",".mjs",".ts",".jsx",".tsx","/index.js","/index.ts")]
        hits=[p for p in options if p in files]
        if len(hits)==1:
            out.append({"target":hits[0],"line":i})
    return out

def source_language(path):
    ext=posixpath.splitext(path)[1].lower()
    return "json" if ext==".json" else "python" if ext==".py" else "javascript" if ext in (".js",".mjs",".ts",".jsx",".tsx") else None

def audit_sources(files, selected=None):
    coverage={k:{"total":0,"parsed":0,"failed":0} for k in ("json","python","javascript")}
    references=[]
    errors=[]
    unsupported=[]
    for path in sorted(files if selected is None else selected):
        content=files[path]
        lang=source_language(path)
        if lang is None:
            unsupported.append(path)
            continue
        counter=coverage[lang]
        counter["total"]+=1
        try:
            if lang=="json":
                rows=project_json_paths(json.loads(content),path,files)
            elif lang=="python":
                rows=project_python_imports(content,path,files)
            else:
                rows=js_refs(content,path,files)
            counter["parsed"]+=1
        except (ValueError,TypeError,SyntaxError,UnicodeError,RecursionError) as exc:
            counter["failed"]+=1
            errors.append({"path":path,"type":type(exc).__name__})
            continue
        for row in rows:
            references.append({"source":path,"target":row["target"],"method":{"json":"json_pointer","python":"python_ast_import","javascript":"js_static_import_lexical"}[lang],"selector":row.get("pointer",row.get("line"))})
    return {"coverage":coverage,"references":references,"errors":errors,"unsupported":unsupported}


def audit_incremental(old_inventory,new_inventory,previous,read_file,*,complete=False):
    """Recompute an audit using a verified prior report and two complete inventories.

    read_file(path, expected_blob) must verify the returned blob at the pinned
    revision. No I/O, publication or credential handling is performed here.
    Path additions/removals can change ambiguous or previously unresolved
    references, so they trigger a conservative rescan of all supported sources.
    """
    if complete is not True:
        raise ValueError("complete inventories required")
    for inventory in (old_inventory,new_inventory):
        if not isinstance(inventory,dict) or any(
            not isinstance(p,str) or not p or not isinstance(b,str) or not b
            for p,b in inventory.items()
        ):
            raise ValueError("invalid inventory")
    if not isinstance(previous,dict) or not callable(read_file):
        raise ValueError("invalid prior audit or reader")
    languages=("json","python","javascript")
    methods={"json":"json_pointer","python":"python_ast_import","javascript":"js_static_import_lexical"}

    def coverage_for(inventory,errors):
        counts={k:{"total":0,"parsed":0,"failed":0} for k in languages}
        failed=set()
        for error in errors:
            if not isinstance(error,dict) or not isinstance(error.get("path"),str) or not isinstance(error.get("type"),str):
                raise ValueError("invalid audit error")
            path=error["path"]
            if path not in inventory or not source_language(path) or path in failed:
                raise ValueError("unbound or duplicate audit error")
            failed.add(path)
        for path in inventory:
            lang=source_language(path)
            if lang:
                counts[lang]["total"]+=1
                counts[lang]["failed" if path in failed else "parsed"]+=1
        return counts,failed

    refs=previous.get("references")
    errors=previous.get("errors")
    unsupported=sorted(p for p in old_inventory if not source_language(p))
    if not isinstance(refs,list) or not isinstance(errors,list) or previous.get("unsupported")!=unsupported:
        raise ValueError("incomplete prior audit")
    counts,failed=coverage_for(old_inventory,errors)
    if previous.get("coverage")!=counts:
        raise ValueError("prior coverage does not match inventory")
    for ref in refs:
        if not isinstance(ref,dict) or not isinstance(ref.get("source"),str) or not isinstance(ref.get("target"),str):
            raise ValueError("invalid prior reference")
        source,target=ref["source"],ref["target"]
        if source not in old_inventory or target not in old_inventory or source in failed or not source_language(source):
            raise ValueError("unbound prior reference")
        if ref.get("method")!=methods[source_language(source)] or "selector" not in ref:
            raise ValueError("invalid prior reference evidence")

    delta=diff_inventory(old_inventory,new_inventory)
    path_set_changed=bool(delta["added"] or delta["removed"])
    changed=set(delta["changed"])
    rescan=sorted(p for p in new_inventory if source_language(p) and (path_set_changed or p in changed))
    rescan_set=set(rescan)
    files=dict.fromkeys(new_inventory,"")
    for path in rescan:
        files[path]=read_file(path,new_inventory[path])
        if not isinstance(files[path],str):
            raise ValueError("reader did not return verified text: "+path)
    partial=audit_sources(files,selected=rescan)
    kept_refs=[r for r in refs if r["source"] in new_inventory and r["source"] not in rescan_set]
    kept_errors=[e for e in errors if e["path"] in new_inventory and e["path"] not in rescan_set]
    merged_refs=sorted(kept_refs+partial["references"],key=lambda r:r["source"])
    merged_errors=sorted(kept_errors+partial["errors"],key=lambda e:e["path"])
    coverage,_=coverage_for(new_inventory,merged_errors)
    refresh_targets=sorted({(r["source"],r["target"]) for r in kept_refs if r["target"] in changed})
    audit={"coverage":coverage,"references":merged_refs,"errors":merged_errors,
           "unsupported":sorted(p for p in new_inventory if not source_language(p))}
    return {"audit":audit,"delta":delta,"rescanned_sources":rescan,
            "refresh_target_evidence":[{"source":s,"target":t} for s,t in refresh_targets],
            "unsupported_changed":sorted(p for p in delta["added"]+delta["changed"]+delta["removed"] if not source_language(p))}

def audit_checkout():
    """Only tracked public checkout files; no symlink traversal."""
    import subprocess
    from pathlib import Path
    root=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip())
    tracked=subprocess.check_output(["git","ls-files","-z"],cwd=root).decode().split("\0")
    files={}
    for path in sorted(set(filter(None,tracked))):
        p=root/path
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
            continue
        if p.suffix.lower() in (".json",".py",".js",".mjs",".ts",".jsx",".tsx"):
            try:
                files[path]=p.read_text(encoding="utf-8")
            except UnicodeError:
                files[path]=None
        else:
            files[path]=""
    result=audit_sources(files)
    result["commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()
    result["tracked_regular_files"]=len(files)
    return result

if __name__=="__main__":
    result=audit_checkout()
    refs=result.pop("references")
    unsupported=result.pop("unsupported")
    result["unsupported_count"]=len(unsupported)
    result["reference_count"]=len(refs)
    print("ZKG_AUDIT_SUMMARY "+json.dumps(result,separators=(",",":")))
    for i in range(0,len(refs),30):
        print("ZKG_AUDIT_REFS "+json.dumps(refs[i:i+30],separators=(",",":")))
