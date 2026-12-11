import streamlit as st
import random
import string
import hashlib
import urllib.parse

st.set_page_config(
    page_title="Rack Monitor & Fava Search",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
.rack-wrapper {
    border: 2px solid #1e1e1e;
    background-color: #000000;
    margin-bottom: 16px;
    font-family: 'Courier New', Courier, monospace;
    overflow-x: auto;
}
.rack-header {
    background-color: #ffffff;
    color: #222222;
    padding: 4px 6px;
    font-size: 10px;
    font-family: Arial, sans-serif;
    border-bottom: 2px solid #000000;
    line-height: 1.25;
    word-break: break-word;
}
.rack-header a {
    color: #1a73e8;
    text-decoration: none;
    font-weight: bold;
}
.rack-top-bar {
    background-color: #000000;
    color: #ffffff;
    text-align: center;
    font-size: 10px;
    padding: 2px 0;
    font-weight: bold;
}
.rack-row {
    display: flex;
    border-bottom: 1px solid #000000;
    min-height: 92px;
}
.slot-label {
    width: 38px;
    background-color: #050505;
    color: #e5e5e5;
    font-size: 8.5px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-right: 1px solid #222;
    flex-shrink: 0;
    font-weight: bold;
    text-align: center;
}
.nodes-container {
    display: flex;
    flex: 1;
    min-width: 0;
}
.node-cell {
    flex: 1;
    min-width: 0;
    border-right: 1px solid rgba(0, 0, 0, 0.25);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 3px 0;
    text-decoration: none !important;
}
.node-cell:last-child {
    border-right: none;
}
.node-ok {
    background-color: #a9d6e5;
    color: #16324f;
}
.node-fail {
    background-color: #ff3b1f;
    color: #ffffff;
    cursor: pointer;
}
.node-fail:hover {
    filter: brightness(1.15);
}
.vertical-sn {
    writing-mode: vertical-rl;
    text-orientation: mixed;
    font-size: 8px;
    font-weight: bold;
    letter-spacing: 0.2px;
    white-space: nowrap;
    overflow: hidden;
    max-height: 86px;
    color: inherit !important;
}
.switch-row {
    min-height: 26px !important;
}
.node-switch {
    flex: 1;
    background-color: #69f079;
    color: #0b3d14;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 9.5px;
    font-weight: bold;
    padding: 2px;
    text-align: center;
}
.rack-bottom-bar {
    background-color: #000000;
    height: 10px;
    width: 100%;
}
.tests-table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 8px;
    font-size: 13px;
}
.tests-table th, .tests-table td {
    border: 1px solid #333;
    padding: 8px 10px;
    text-align: left;
}
.tests-table th {
    background-color: #1a1a1a;
    color: #ffffff;
}
.fail-link {
    display: inline-block;
    background-color: #ff3b1f;
    color: #ffffff !important;
    padding: 3px 8px;
    border-radius: 4px;
    text-decoration: none !important;
    font-weight: bold;
    font-size: 12px;
}
.fail-link:hover {
    filter: brightness(1.15);
}
</style>
""", unsafe_allow_html=True)

FAULT_COMPONENTS = ["DIMM", "CPU", "Mainboard", "NIC Card"]
FIXED_SEED = 101

def _seeded_rng(seed_text: str) -> random.Random:
    digest = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))

def generate_sn(rng: random.Random, prefix: str = "BZA10H") -> str:
    mid = "A001664802"
    suffix = "".join(rng.choices(string.ascii_uppercase + string.digits, k=4))
    return f"{prefix}{mid}{suffix}"

def generate_switch_sn(rng: random.Random) -> str:
    return "JPN" + "".join(rng.choices(string.ascii_uppercase + string.digits, k=7))

def build_fault_details(sn: str, rack_code: str, slot: str, component: str | None = None):
    rng = _seeded_rng(f"{sn}-{rack_code}-{slot}")
    comp = component if component in FAULT_COMPONENTS else rng.choice(FAULT_COMPONENTS)

    error_pairs = {
        "DIMM": (
            f"2026-12-11 10:14:18 [ERROR] DIMM_ECC: Uncorrectable memory error on DIMM_A1 (SN: {sn}) - Rank 1 bank conflict",
            f"2026-12-11 10:14:34 [ERROR] DIMM_TRAIN: Margin check failed on slot {slot} DIMM_A1 (SN: {sn}) - Lane DQ04 stuck high"
        ),
        "CPU": (
            f"2026-12-11 10:14:19 [ERROR] CPU_MCA: Machine Check Exception on Socket 0 Core 14 (SN: {sn}) - Bus/Interconnect error",
            f"2026-12-11 10:14:36 [ERROR] CPU_THERM: PROCHOT# assertion timeout on CPU0 (SN: {sn}) - Core fault during stress load"
        ),
        "Mainboard": (
            f"2026-12-11 10:14:21 [ERROR] MB_PCIE: Mainboard root port 0x1C link down (SN: {sn}) - VRM rail V12_MB drop detected",
            f"2026-12-11 10:14:38 [ERROR] MB_LPC: Mainboard super-I/O / CPLD bus timeout on {slot} (SN: {sn}) - Hardware fault"
        ),
        "NIC Card": (
            f"2026-12-11 10:14:20 [ERROR] NIC_LINK: NIC Card port ens3f0 link flap / RX CRC storm (SN: {sn}) - SFP28 signal loss",
            f"2026-12-11 10:14:37 [ERROR] NIC_DMA: NIC Card PCIe DMA descriptor ring hang (SN: {sn}) - Reset failed on {slot}"
        ),
    }
    err_line_1, err_line_2 = error_pairs[comp]

    # Exactamente 20 líneas; solo 2 contienen [ERROR]
    lines = [
        f"2026-12-11 10:14:01 [INFO] BMC_INIT: Starting diagnostic sequence for SN={sn} at {rack_code} [{slot}]",
        f"2026-12-11 10:14:03 [INFO] IPMI_SENSOR: Ambient inlet temp = 23.8 C - Normal",
        f"2026-12-11 10:14:05 [INFO] PSU_STATUS: PSU1=OK PSU2=OK Redundancy=Active",
        f"2026-12-11 10:14:07 [INFO] FW_CHECK: BMC v2.94 / BIOS v4.18.02 checksum verified",
        f"2026-12-11 10:14:10 [INFO] TOPOLOGY_SCAN: Enumerating CPU, DIMM, Mainboard and NIC Card devices",
        f"2026-12-11 10:14:12 [INFO] MEM_INIT: Initializing DDR5 channels on {slot}",
        f"2026-12-11 10:14:14 [INFO] CPU_INIT: Bringing up logical processors on {rack_code}",
        f"2026-12-11 10:14:16 [INFO] MB_POWER: Mainboard power good signals asserted",
        err_line_1,
        f"2026-12-11 10:14:24 [INFO] NIC_PROBE: Querying controller telemetry and EEPROM",
        f"2026-12-11 10:14:26 [INFO] STORAGE_CHECK: NVMe namespaces responding normally",
        f"2026-12-11 10:14:28 [INFO] FAN_CTRL: Adjusting fan profile to high-airflow diagnostic mode",
        f"2026-12-11 10:14:30 [INFO] STRESS_SUITE: Running targeted hardware validation loop",
        f"2026-12-11 10:14:32 [INFO] SEL_LOG: Recording telemetry snapshot to local buffer",
        err_line_2,
        f"2026-12-11 10:14:40 [INFO] FAVA_AGENT: Tagging suspect FRU component={comp}",
        f"2026-12-11 10:14:42 [INFO] LED_STATE: Front/rear fault LED switched to solid AMBER",
        f"2026-12-11 10:14:44 [INFO] QUARANTINE: Isolating unit SN={sn} from active test pool",
        f"2026-12-11 10:14:46 [INFO] REPORT_GEN: Packaging 20-line diagnostic log for {rack_code}",
        f"2026-12-11 10:14:48 [INFO] DIAG_END: Completed with failure on component={comp}."
    ]
    assert len(lines) == 20
    assert sum(1 for l in lines if "[ERROR]" in l) == 2

    tests = [
        {"id": "TST-101", "component": "Mainboard", "name": "Power Rail & CPLD Bus Check", "duration": "01m 15s", "failed": comp == "Mainboard"},
        {"id": "TST-102", "component": "CPU", "name": "Core MCE & Thermal Stress", "duration": "06m 40s", "failed": comp == "CPU"},
        {"id": "TST-103", "component": "DIMM", "name": "DDR5 ECC & Pattern Training", "duration": "09m 10s", "failed": comp == "DIMM"},
        {"id": "TST-104", "component": "NIC Card", "name": "Link Stability & DMA Loopback", "duration": "03m 25s", "failed": comp == "NIC Card"},
        {"id": "TST-105", "component": "System", "name": "BMC SEL & Sensor Telemetry", "duration": "00m 55s", "failed": False},
    ]

    return {
        "component": comp,
        "tests": tests,
        "log": "\n".join(lines),
    }

def build_all_stacks(seed_base: int = FIXED_SEED):
    racks_db = {}
    slots_layout = [
        ("A35-36", "nodes"),
        ("A28-29", "nodes"),
        ("A21-22", "nodes"),
        ("A18-19", "switch"),
        ("A11-12", "nodes"),
        ("A4-5", "nodes"),
    ]

    for stack_num in range(1, 6):
        stack_name = f"Stack 0{stack_num}"
        racks_db[stack_name] = []
        for r_idx in range(5):
            rng = _seeded_rng(f"seed-{seed_base}-{stack_name}-rack-{r_idx}")
            rack_uid = f"{rng.randint(16000000, 16999999)}"
            part_num = f"15-{rng.randint(100000, 109999)}"
            rk_code = f"RK-{rng.randint(200, 299)}"
            stage = rng.choice(["SENTINELDOME_TUR_T1", "SENTINELDOME_L11_T2", "ORION_CLUSTER_T1"])
            elapsed = f"{rng.randint(1, 14)}h{rng.randint(10, 59)}m"

            fail_mode = rng.choice(["row", "scattered", "row"])
            failed_row_target = rng.choice(["A35-36", "A28-29", "A21-22", "A11-12"]) if fail_mode == "row" else None

            rows = []
            rack_has_fail = False
            for slot_name, row_type in slots_layout:
                if row_type == "switch":
                    rows.append({
                        "slot": slot_name,
                        "type": "switch",
                        "sn": generate_switch_sn(rng)
                    })
                else:
                    nodes = []
                    for n_i in range(8):
                        is_failed = False
                        if fail_mode == "row" and slot_name == failed_row_target:
                            is_failed = True
                        elif fail_mode == "scattered" and rng.random() < 0.18:
                            is_failed = True

                        if is_failed:
                            rack_has_fail = True

                        sn = generate_sn(rng)
                        fault_data = build_fault_details(sn, rk_code, slot_name) if is_failed else None
                        nodes.append({
                            "sn": sn,
                            "status": "FAIL" if is_failed else "OK",
                            "code": 58 if is_failed else rng.choice([93, 84, 82, 2]),
                            "stack": stack_name,
                            "rack_code": rk_code,
                            "rack_uid": rack_uid,
                            "slot": slot_name,
                            "position": n_i + 1,
                            "fault": fault_data,
                        })
                    rows.append({
                        "slot": slot_name,
                        "type": "nodes",
                        "nodes": nodes
                    })

            if not rack_has_fail:
                target_row = next(r for r in rows if r["type"] == "nodes")
                target_node = target_row["nodes"][0]
                target_node["status"] = "FAIL"
                target_node["code"] = 58
                target_node["fault"] = build_fault_details(target_node["sn"], rk_code, target_row["slot"])

            racks_db[stack_name].append({
                "uid": rack_uid,
                "part_num": part_num,
                "rk_code": rk_code,
                "stage": stage,
                "elapsed": elapsed,
                "rows": rows,
            })
    return racks_db

if "racks_data" not in st.session_state:
    st.session_state.racks_data = build_all_stacks(FIXED_SEED)

def find_node_and_rack(target_sn: str):
    clean = target_sn.strip().upper()
    for stack_name, racks in st.session_state.racks_data.items():
        for rack in racks:
            for row in rack["rows"]:
                if row["type"] == "nodes":
                    for node in row["nodes"]:
                        if node["sn"].upper() == clean:
                            return node, rack
    return None, None

def render_rack_html(rack, highlight_sn: str | None = None):
    highlight_clean = highlight_sn.strip().upper() if highlight_sn else None
    parts = [
        '<div class="rack-wrapper">',
        f'<div class="rack-header"><a href="#">{rack["uid"]}</a> - {rack["part_num"]} - <b>{rack["rk_code"]}</b> - {rack["stage"]} - {rack["elapsed"]} (<a href="#">Logs</a>)</div>',
        '<div class="rack-top-bar">1</div>'
    ]

    for row in rack["rows"]:
        if row["type"] == "switch":
            parts.append(
                f'<div class="rack-row switch-row">'
                f'<div class="slot-label">{row["slot"]}</div>'
                f'<div class="node-switch">{row["sn"]} &#8635;</div>'
                f'</div>'
            )
        else:
            row_html = [
                '<div class="rack-row">',
                f'<div class="slot-label">{row["slot"]}</div>',
                '<div class="nodes-container">'
            ]
            for node in row["nodes"]:
                is_target = highlight_clean and node["sn"].upper() == highlight_clean
                label_txt = f"★ {node['sn']} {node['code']}" if is_target else f"{node['sn']} {node['code']}"
                if node["status"] == "FAIL":
                    encoded_sn = urllib.parse.quote(node["sn"])
                    comp_name = node["fault"]["component"] if node.get("fault") else "Hardware"
                    row_html.append(
                        f'<a href="?fail_sn={encoded_sn}" target="_blank" '
                        f'class="node-cell node-fail" title="Falla en {comp_name} ({node["sn"]}) - Click para ver pruebas">'
                        f'<span class="vertical-sn">{label_txt}</span>'
                        f'</a>'
                    )
                else:
                    row_html.append(
                        f'<div class="node-cell node-ok" title="{node["sn"]} - OK">'
                        f'<span class="vertical-sn">{label_txt}</span>'
                        f'</div>'
                    )
            row_html.append('</div></div>')
            parts.append("".join(row_html))

    parts.append('<div class="rack-bottom-bar"></div></div>')
    return "".join(parts)

# --- VISTA AL HACER CLIC EN UNA UNIDAD ROJA ---
query_params = st.query_params
if "fail_sn" in query_params:
    target_sn = query_params["fail_sn"].strip()
    show_log = query_params.get("view_log", "") == "1"

    node_info, _ = find_node_and_rack(target_sn)
    if not node_info:
        fault_data = build_fault_details(target_sn, "RK-270", "A21-22")
        node_info = {
            "sn": target_sn,
            "status": "FAIL",
            "stack": "Stack 01",
            "rack_code": "RK-270",
            "rack_uid": "16883116",
            "slot": "A21-22",
            "position": 1,
            "fault": fault_data,
        }
    elif not node_info.get("fault"):
        node_info["fault"] = build_fault_details(
            node_info["sn"],
            node_info["rack_code"],
            node_info["slot"]
        )

    fault_data = node_info["fault"]
    encoded_sn = urllib.parse.quote(node_info["sn"])
    log_url = f"?fail_sn={encoded_sn}&view_log=1"

    st.title(f"🚨 Pruebas de Unidad Fallada: `{node_info['sn']}`")

    c1, c2, c3 = st.columns(3)
    c1.metric("Ubicación", f"{node_info['stack']} / {node_info['rack_code']}")
    c2.metric("Slot / Bay", f"{node_info['slot']} / Bay {node_info['position']}")
    c3.metric("Estado", "FAIL")

    st.divider()
    st.subheader("📋 Lista de Pruebas")
    st.caption("Haz clic en la opción de la prueba que falló para abrir el log de 20 líneas.")

    table_rows = []
    for t in fault_data["tests"]:
        if t["failed"]:
            result_cell = f'<a href="{log_url}" target="_blank" class="fail-link">FAIL — Ver log</a>'
        else:
            result_cell = "PASS"
        table_rows.append(
            f"<tr>"
            f"<td>{t['id']}</td>"
            f"<td>{t['component']}</td>"
            f"<td>{t['name']}</td>"
            f"<td>{t['duration']}</td>"
            f"<td>{result_cell}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <table class="tests-table">
            <thead>
                <tr>
                    <th>Test ID</th>
                    <th>Componente</th>
                    <th>Prueba</th>
                    <th>Duración</th>
                    <th>Resultado</th>
                </tr>
            </thead>
            <tbody>
                {"".join(table_rows)}
            </tbody>
        </table>
        """,
        unsafe_allow_html=True
    )

    if show_log:
        st.divider()
        st.subheader(f"📄 Log de Error ({fault_data['component']} — 20 líneas)")
        st.code(fault_data["log"], language="log")

    st.stop()

# --- MENÚ LATERAL SUPERIOR IZQUIERDO ---
with st.sidebar:
    st.markdown("### 🎛️ Navegación")
    selected_option = st.selectbox(
        "Selecciona una vista:",
        options=["Stack 01", "Stack 02", "Stack 03", "Stack 04", "Stack 05", "Fava Search"],
        index=0
    )

# --- VISTAS STACK 01 AL 05 ---
if selected_option in ["Stack 01", "Stack 02", "Stack 03", "Stack 04", "Stack 05"]:
    st.subheader(f"🖥️ Monitoreo en Tiempo Real — {selected_option}")
    st.caption("Haz clic sobre cualquier unidad en **rojo** para ver su lista de pruebas.")

    racks_list = st.session_state.racks_data[selected_option]
    cols = st.columns(5, gap="small")
    for idx, rack in enumerate(racks_list):
        with cols[idx]:
            st.markdown(render_rack_html(rack), unsafe_allow_html=True)

# --- VISTA 6: FAVA SEARCH ---
elif selected_option == "Fava Search":
    st.subheader("🔍 Fava Search — Buscador de Unidades Falladas")
    st.write("Ingresa un SN fallado para visualizar el **rack**. Haz clic en la unidad fallada para ver sus pruebas y el log.")

    failed_entries = []
    for stack_name, racks in st.session_state.racks_data.items():
        for rack in racks:
            for row in rack["rows"]:
                if row["type"] == "nodes":
                    for node in row["nodes"]:
                        if node["status"] == "FAIL":
                            failed_entries.append((node, rack))

    search_query = st.text_input(
        "Buscar por Número de Serie (SN):",
        placeholder="Escribe o pega un SN fallado..."
    ).strip().upper()

    if search_query:
        matches = [(n, r) for n, r in failed_entries if search_query in n["sn"].upper()]
    else:
        matches = []

    if not search_query:
        st.info("Ingresa un número de serie (SN) de una unidad fallada para mostrar su rack.")
    elif matches:
        st.markdown(f"**Racks con coincidencia:** `{len(matches)}`")
        for node, rack in matches:
            st.markdown(f"### {node['stack']} — {rack['rk_code']} (SN: `{node['sn']}`)")
            st.markdown(render_rack_html(rack, highlight_sn=node["sn"]), unsafe_allow_html=True)
    else:
        st.warning("No se encontró ninguna unidad fallada con ese SN.")