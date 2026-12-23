"""nmcli para Windows: estado y redes Wi-Fi con la API de Windows (winrt)."""
import asyncio
import os
import subprocess
import sys

WIN = sys.platform == "win32"
PIDIO = False


def estado():
    """{tipo: 'wifi'|'ethernet'|'', nombre, señal, internet}"""
    if not WIN:
        return {"tipo": "ethernet", "nombre": "Cable", "senal": 0, "internet": True}
    from winrt.windows.networking.connectivity import NetworkConnectivityLevel, NetworkInformation
    p = NetworkInformation.get_internet_connection_profile()
    if p is None:
        return {"tipo": "", "nombre": "", "senal": 0, "internet": False}
    wifi = p.is_wlan_connection_profile
    barras = p.get_signal_bars()
    return {"tipo": "wifi" if wifi else "ethernet", "nombre": p.profile_name, "senal": (barras or 0) * 20,
            "internet": p.get_network_connectivity_level() == NetworkConnectivityLevel.INTERNET_ACCESS}


async def _radio(que=None):
    from winrt.windows.devices.radios import Radio, RadioKind, RadioState
    for r in await Radio.get_radios_async():
        if r.kind == RadioKind.WI_FI:
            if que is not None:
                await r.set_state_async(RadioState.ON if que else RadioState.OFF)
            return r.state == RadioState.ON
    return None


async def _adaptador():
    from winrt.windows.devices.wifi import WiFiAdapter
    a = await WiFiAdapter.find_all_adapters_async()
    return a[0] if len(a) else None


async def _redes(escanear):
    a = await _adaptador()
    if a is None:
        return []
    if escanear:
        await a.scan_async()
    act = estado()
    return [{"ssid": n.ssid, "bssid": n.bssid, "senal": n.signal_bars * 25, "mhz": n.channel_center_frequency_in_kilohertz // 1000,
             "seg": "" if "OPEN" in str(n.security_settings.network_authentication_type.name) else "WPA2",
             "activa": act["tipo"] == "wifi" and act["nombre"] == n.ssid} for n in a.network_report.available_networks if n.ssid]


async def _conecta(ssid, clave):
    from winrt.windows.devices.wifi import WiFiConnectionStatus, WiFiReconnectionKind
    from winrt.windows.security.credentials import PasswordCredential
    a = await _adaptador()
    n = next((x for x in a.network_report.available_networks if x.ssid == ssid), None) if a else None
    if n is None:
        return False
    if clave:
        c = PasswordCredential()
        c.password = clave
        r = await a.connect_async(n, WiFiReconnectionKind.AUTOMATIC, c)
    else:
        r = await a.connect_async(n, WiFiReconnectionKind.AUTOMATIC)
    return r.connection_status == WiFiConnectionStatus.SUCCESS


def _corre(c, defecto=None):
    try:
        return asyncio.run(c)
    except Exception as e:                                    # noqa: BLE001  sin Wi-Fi o sin permiso de ubicación
        print("[wifi]", type(e).__name__, e, file=sys.stderr)
        return defecto


def nmcli(a, sale, alto):
    t = " ".join(a)
    if a[:1] == ["monitor"]:
        antes = None
        while not alto.wait(4):
            e = estado()
            if e != antes:
                sale(f"cambio {e['nombre']}\n")
            antes = e
        return 0
    if "TYPE,STATE" in t:
        e = estado()
        radio = _corre(_radio()) if WIN else None
        if radio is not None:
            sale(f"wifi:{'connected' if e['tipo'] == 'wifi' else 'disconnected' if radio else 'unavailable'}\n")
        if e["tipo"] == "ethernet":
            sale("ethernet:connected\n")
        sale(("full" if e["internet"] else "none") + "\n")
        return 0
    if "c show --active" in t:
        sale(estado()["nombre"] + "\n")
        return 0
    if "IN-USE" in t:
        sale(f"{estado()['senal']}\n")
        return 0
    if a[:2] == ["radio", "wifi"]:
        if len(a) > 2:
            _corre(_radio(a[2] == "on"))
        else:
            sale("enabled\n" if WIN and _corre(_radio()) else "disabled\n")
        return 0
    if not WIN:
        return 1
    if "connect" in a:
        ssid = a[a.index("connect") + 1]
        r = subprocess.run(["netsh", "wlan", "connect", f"name={ssid}"], creationflags=0x08000000)      # red ya guardada
        return 0 if r.returncode == 0 or _corre(_conecta(ssid, os.environ.get("PASSWORD", "")), False) else 1
    if "down" in a:
        return subprocess.run(["netsh", "wlan", "disconnect"], creationflags=0x08000000).returncode
    # Buscar redes hace que Windows pida permiso de ubicación: solo cuando Lalo abre la lista de Wi-Fi
    global PIDIO
    PIDIO = PIDIO or "--rescan" in a
    if not PIDIO:
        e = estado()
        sale(f"yes:{e['senal']}:0:{e['nombre'].replace(':', chr(92) + ':')}::WPA2\n" if e["tipo"] == "wifi" else "\n")
        return 0
    redes = _corre(_redes("--rescan" in a), [])
    for r in redes:
        sale(f"{'yes' if r['activa'] else 'no'}:{r['senal']}:{r['mhz']}:{r['ssid'].replace(':', chr(92) + ':')}:"
             f"{r['bssid'].replace(':', chr(92) + ':')}:{r['seg']}\n")
    if not redes:
        sale("\n")
    return 0
