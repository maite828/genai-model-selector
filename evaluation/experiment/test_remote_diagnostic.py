from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock,patch

from external import load_external
from evaluation.experiment import remote_diagnostic as m


class RemoteFinancialGates(unittest.IsolatedAsyncioTestCase):
    async def check_blocked(self,config):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir();configfile=root/'data/groq.external.json';configfile.write_text('{}')
            folder=root/'diagnostic';folder.mkdir();cases=folder/'cases.json';cases.write_text('[]')
            (folder/'plan.json').write_text(json.dumps({'source_sha256':{},
                'provider_config_sha256':m.cfg.sha(configfile),'cases_sha256':m.cfg.sha(cases)}))
            send=AsyncMock()
            with patch.object(m,'ROOT',root),patch.object(m,'load_external',return_value=config),\
                 patch.object(m,'read_key',return_value='fictional-test-only'),\
                 patch.object(m,'execute_provider',send),patch.dict(os.environ,{}):
                with self.assertRaises(ValueError):await m.execute(folder)
            send.assert_not_awaited()
            self.assertFalse((folder/'journal.jsonl').exists())

    async def test_expired_free_confirmation_sends_nothing(self):
        c=load_external('config/groq.free.json').model_copy(update={
            'enabled':True,'free_plan_confirmed_at':datetime.now(timezone.utc)-timedelta(days=8)})
        await self.check_blocked(c)

    async def test_paid_mode_is_rejected_even_if_called_explicitly(self):
        c=load_external('config/groq.free.json').model_copy(update={'enabled':True,'mode':'paid'})
        await self.check_blocked(c)


if __name__=='__main__':unittest.main()
