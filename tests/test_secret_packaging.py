import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from scripts import secret_scan, package_sample


class SecretPackagingTests(unittest.TestCase):
    def test_detection_and_placeholder_without_reporting_values(self):
        example=('s'+'k'+'-'+'x'*35).encode()
        self.assertTrue(secret_scan.findings(example))
        self.assertTrue(secret_scan.findings(b'\x00'+example))
        self.assertFalse(secret_scan.findings(b'OPENAI_API_KEY=YOUR_OPENAI_API_KEY_HERE\n'))
        self.assertTrue(secret_scan.findings(b'OPENAI_API_KEY=private-test-value\n'))
        self.assertTrue(secret_scan.findings(b'PASSWORD=private-test-value\n'))

    def test_private_artifact_paths(self):
        for name in ('.env','nested/.env.production','data/account.db','x/ledger.sqlite3','models/a.gguf','models/a.onnx.json','finance_backup.csv','voice.wav','credential.pem'):
            self.assertTrue(secret_scan.private_path(name),name)
        self.assertFalse(secret_scan.private_path('.env.example'))

    def test_source_zip_excludes_private_and_refuses_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'services').mkdir();(root/'data').mkdir()
            (root/'app.py').write_text('print(1)\n');(root/'.env.example').write_text('OPENAI_API_KEY=YOUR_OPENAI_API_KEY_HERE\n')
            (root/'services'/'x.py').write_text('x=1\n');(root/'.env').write_text('private local value\n')
            (root/'data'/'account.db').write_bytes(b'private database');(root/'model.gguf').write_bytes(b'weights')
            output=root/'sample.zip';package_sample.create(root,output)
            with zipfile.ZipFile(output) as z:
                names=set(z.namelist());self.assertIn('.env.example',names);self.assertIn('services/x.py',names)
                self.assertNotIn('.env',names);self.assertNotIn('data/account.db',names);self.assertNotIn('model.gguf',names)
            (root/'services'/'x.py').write_text('value="'+('s'+'k'+'-'+'x'*35)+'"\n')
            with self.assertRaises(ValueError):package_sample.create(root,root/'blocked.zip')
            self.assertFalse((root/'blocked.zip').exists())

    def test_gitignore_on_isolated_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);proc=subprocess.run(['git','init','-q',str(root)],capture_output=True)
            if proc.returncode:self.skipTest('git unavailable')
            (root/'.gitignore').write_bytes((package_sample.ROOT/'.gitignore').read_bytes())
            paths=['.env','x.env','data/private.csv','exports/private.csv','data/account.db','other/ledger.db','backups/copy.bak','models/weights.gguf','voice.wav','archive.zip']
            for name in paths:
                if name=='x.env':continue # a plain .env filename, not every arbitrary *.env file
                result=subprocess.run(['git','-C',str(root),'check-ignore','-q',name],capture_output=True)
                self.assertEqual(result.returncode,0,name)
            allowed=subprocess.run(['git','-C',str(root),'check-ignore','-q','.env.example'],capture_output=True)
            self.assertNotEqual(allowed.returncode,0)

if __name__=='__main__':unittest.main()
