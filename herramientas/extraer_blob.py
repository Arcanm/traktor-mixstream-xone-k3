"""Saca el bloque binario del controlador (DeviceIO.Config.Controller) de un .tsi de Traktor.

build_tsi.py recibe este bloque binario de las plantillas de fabrica de Traktor
(Pioneer DDJ-FLX4 y DDJ-T1), no el .tsi directo.
Uso: python3 extraer_blob.py <archivo.tsi> <salida.bin>
"""
import base64, re, sys

xml = open(sys.argv[1], encoding='utf-8').read()
m = re.search(r'Name="DeviceIO\.Config\.Controller" Type="3" Value="([^"]*)"', xml)
if not m:
    sys.exit('No encontre DeviceIO.Config.Controller en ' + sys.argv[1])
data = base64.b64decode(m.group(1))
open(sys.argv[2], 'wb').write(data)
print('ok', len(data), 'bytes ->', sys.argv[2])
