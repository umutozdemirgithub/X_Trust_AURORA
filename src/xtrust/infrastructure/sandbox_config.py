"""Windows Sandbox configuration contract, not an isolation attestation."""
from pathlib import PureWindowsPath
import xml.etree.ElementTree as ET


def _folder(value: str) -> PureWindowsPath:
    if type(value) is not str or not value or any(ord(c) < 32 for c in value):
        raise ValueError('Invalid folder')
    p = PureWindowsPath(value)
    if (not p.is_absolute() or len(p.drive) != 2 or p.drive[1] != ':'
            or len(p.parts) < 3 or '..' in p.parts
            or any(any(c in part for c in '<>:"|?*') or part.endswith(('.', ' '))
                   or PureWindowsPath(part).is_reserved() for part in p.parts[1:])):
        raise ValueError('Expected dedicated local staging folder')
    return p


def build_config(input_folder: str, output_folder: str) -> bytes:
    """Generate configuration only. Host must independently verify ACLs and reparse points."""
    source, target = _folder(input_folder), _folder(output_folder)
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Staging folders must be disjoint')
    root = ET.Element('Configuration')
    for key in ('Networking', 'VGpu', 'AudioInput', 'VideoInput', 'ClipboardRedirection', 'PrinterRedirection'):
        ET.SubElement(root, key).text = 'Disable'
    ET.SubElement(root, 'ProtectedClient').text = 'Enable'
    mappings = ET.SubElement(root, 'MappedFolders')
    for host, guest, readonly in ((source, r'C:\XTrustInput', 'true'), (target, r'C:\XTrustOutput', 'false')):
        mapping = ET.SubElement(mappings, 'MappedFolder')
        for key, value in (('HostFolder', str(host)), ('SandboxFolder', guest), ('ReadOnly', readonly)):
            ET.SubElement(mapping, key).text = value
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)
