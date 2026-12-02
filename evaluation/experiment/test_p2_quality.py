import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock,patch

from evaluation.experiment import p2_quality as q


class P2QualityTests(unittest.IsolatedAsyncioTestCase):
 def test_packets_do_not_send_generator_identity_or_expected_control_labels(self):
  case={'privacy':'public','public_synthetic':True,'task':'summary','prompt':'Resume la ficha ficticia: siete libros.',
   'expected_points':['Siete libros','Ficha ficticia','Resumen'], 'critical_errors':['Cambiar siete'],
   'format_checks':['Una frase','Máximo 20 palabras'],'generator_slot':'PRIVATE_SLOT','latency_ms':12345}
  packet=q.open_packet(case,'La ficha tiene siete libros.','OPEN-001')
  text=q.parent.payload(packet)
  self.assertNotIn('PRIVATE_SLOT',text);self.assertNotIn('latency_ms',text)
  self.assertEqual(packet['packet']['response'],'La ficha tiene siete libros.')
  case['privacy']='sensitive'
  with self.assertRaises(ValueError):q.open_packet(case,'Private content','OPEN-001')

 async def test_failed_controls_stop_before_credentials_or_paid_call(self):
  with tempfile.TemporaryDirectory() as d,patch.object(q,'load',return_value={}),patch.object(q,'gate',return_value={'passed':False}),patch.object(q.parent,'provider') as provider:
   send=AsyncMock()
   with self.assertRaises(ValueError):await q.run(Path(d),'P2',executor=send)
   provider.assert_not_called();send.assert_not_awaited()

 async def test_unresolved_marker_prevents_replay(self):
  with tempfile.TemporaryDirectory() as d,patch.object(q,'load',return_value={}):
   folder=Path(d);(folder/'active-CONTROL-001.json').write_text('{}');send=AsyncMock()
   with self.assertRaises(ValueError):await q.run(folder,'CONTROL',executor=send)
   send.assert_not_awaited()

 async def test_wrong_phase_cannot_read_or_send_p3(self):
  with patch.object(q,'load') as load:
   with self.assertRaises(ValueError):await q.run(phase='P3',executor=AsyncMock())
   load.assert_not_called()
