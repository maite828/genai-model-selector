import unittest
from evaluation.experiment.code_checks import command,extract,IMAGE


class CodeIsolationChecks(unittest.TestCase):
    def test_no_generated_source_can_change_container_command(self):
        args=command('fixed','/tmp/fixture')
        for option in ['--pull=never','--network=none','--read-only','--cap-drop=ALL',
                       '--security-opt=no-new-privileges','--user=65534:65534',
                       '--pids-limit=32','--memory=128m']:
            self.assertIn(option,args)
        self.assertIn(IMAGE,args)
        self.assertNotIn('/var/run/docker.sock',str(args))
        self.assertNotIn('--privileged',args)

    def test_only_exact_fenced_wrapper_is_extracted_without_repair(self):
        code='def f(x):\n    return x + 1'
        self.assertEqual(extract('```python\n'+code+'\n```'),(code,False))
        self.assertEqual(extract(code),(code,True))
        text='An explanation\n```python\n'+code+'\n```'
        self.assertEqual(extract(text),(text,False))


if __name__=='__main__':unittest.main()
