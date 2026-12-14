"""Read-only hardware tools. Every command is fixed here; the AI cannot type commands."""
import json
import os
import platform
import subprocess

ENV = {"LC_ALL": "C", "PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": os.path.expanduser("~")}


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=True, env=ENV)
        return r.stdout, None
    except FileNotFoundError:
        return None, f"{cmd[0]} is not installed"
    except subprocess.TimeoutExpired:
        return None, f"{cmd[0]} timed out"
    except (OSError, subprocess.CalledProcessError) as e:
        detail = (getattr(e, "stderr", "") or str(e)).strip()
        return None, f"{cmd[0]} failed: {detail}"


def get_ram():
    out, err = run(["free", "-b"])
    if err:
        return {"error": err}
    for line in out.splitlines():
        if line.startswith("Mem:"):
            p = line.split()
            return {"usable_total_gb": round(int(p[1]) / 1024**3, 1),
                    "available_gb": round(int(p[6]) / 1024**3, 1)}
    return {"error": "could not read RAM"}


def get_cpu():
    out, err = run(["lscpu"])
    if err:
        return {"error": err}
    info = {}
    for line in out.splitlines():
        key, _, value = line.partition(":")
        info[key.strip()] = value.strip()
    return {"model": info.get("Model name"), "logical_cpus": info.get("CPU(s)"),
            "architecture": info.get("Architecture")}


def get_disks():
    out, err = run(["lsblk", "-J", "-d", "-o", "NAME,SIZE,TYPE,TRAN,ROTA,MODEL"])
    if err:
        return {"error": err}
    return {"disks": json.loads(out)["blockdevices"]}


def get_gpu():
    out, err = run(["lspci"])
    if err:
        return {"error": err}
    words = ("VGA", "3D controller", "Display controller")
    gpus = [l for l in out.splitlines() if any(w in l for w in words)]
    return {"gpus": gpus} if gpus else {"error": "no GPU visible to this system"}


def parse_memory(text):
    slots, maximum = [], None
    for block in text.split("\n\n"):
        fields = {}
        for line in block.splitlines():
            key, sep, value = line.strip().partition(":")
            if sep:
                fields[key] = value.strip()
        if "Physical Memory Array" in block:
            maximum = fields.get("Maximum Capacity")
        elif "Memory Device" in block and "Size" in fields:
            slots.append(fields["Size"])
    if not slots:
        return {"error": "no memory slot information reported"}
    empty = sum(s == "No Module Installed" for s in slots)
    return {"reported_maximum": maximum, "total_slots": len(slots),
            "free_slots": empty, "slot_sizes": slots,
            "warning": "Firmware data can be wrong and some RAM is soldered. Check the maker's manual."}


def get_memory_slots():
    # sudo -n never asks for a password: without permission it simply fails.
    out, err = run(["sudo", "-n", "/usr/sbin/dmidecode", "-t", "memory"])
    if err:
        return {"error": "Slot details need root. Run 'sudo -v' and then start the chat "
                         f"in the same terminal. ({err})"}
    return parse_memory(out)


TOOLS = {
    "get_ram": (get_ram, "Installed usable RAM and available RAM"),
    "get_cpu": (get_cpu, "CPU model, logical CPU count and architecture"),
    "get_disks": (get_disks, "Disks: size, model, TRAN (nvme/sata/usb), ROTA (spinning)"),
    "get_gpu": (get_gpu, "Graphics cards"),
    "get_memory_slots": (get_memory_slots, "RAM slots, free slots, maximum RAM. Use for upgrade questions"),
}


def call_tool(name):
    if name not in TOOLS:  # allow-list
        return {"error": "unknown tool"}
    try:
        result = TOOLS[name][0]()
    except Exception as e:
        result = {"error": str(e)}
    if "microsoft" in platform.release().lower():
        result["note"] = "Running in WSL: values may describe the virtual machine, not the laptop."
    return result


if __name__ == "__main__":
    for tool_name in TOOLS:
        print(tool_name, call_tool(tool_name))
