import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts import separate_machine_adapter_probe as probe


class SeparateMachineProbeTests(unittest.TestCase):
    def test_git_blob_identity_and_sha256(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample';path.write_bytes(b'abc')
            self.assertEqual(probe.git_blob(path),hashlib.sha1(b'blob 3\0abc').hexdigest())
            self.assertEqual(probe.digest(path,'sha256'),hashlib.sha256(b'abc').hexdigest())

    def test_checkpoint_verification_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);names=['LICENSE','config.json','tokenizer.json','tokenizer_config.json','model.safetensors.index.json','model-00001.safetensors']
            entries=[]
            for name in names:
                path=root/name;path.write_text('Apache License Version 2.0' if name=='LICENSE' else name,encoding='utf8')
                if name.endswith('.safetensors'):
                    entries.append(SimpleNamespace(rfilename=name,lfs={'sha256':probe.digest(path,'sha256')},blob_id=None))
                else:entries.append(SimpleNamespace(rfilename=name,lfs=None,blob_id=probe.git_blob(path)))
            self.assertEqual(set(probe.verify_files(root,entries)),set(names))
            (root/'tokenizer.json').write_text('modified',encoding='utf8')
            with self.assertRaises(ValueError):probe.verify_files(root,entries)

    def test_probe_does_not_reference_dataset_or_optimizer_step(self):
        content=Path(probe.__file__).read_text(encoding='utf8')
        self.assertNotIn('optimizer.step(',content)
        self.assertNotIn('test.jsonl',content)
        self.assertEqual(probe.REVISION,'768f209d9ea81521153ed38c47d515654e938aea')

if __name__=='__main__':unittest.main()
