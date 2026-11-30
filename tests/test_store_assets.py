"""Bundled native resources must be complete and immutable before packaging."""
import hashlib, importlib.util, tempfile, unittest, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('store_assets', ROOT/'scripts/prepare-store-assets.py')
assets = importlib.util.module_from_spec(spec); spec.loader.exec_module(assets)
class StoreAssetTests(unittest.TestCase):
 def test_missing_truncated_and_corrupt_resources_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   root = Path(tmp); path = root/'fixed'; original = b'fixed synthetic runtime'
   lock = {'files':[{'name':'fixed','size':len(original),'sha256':hashlib.sha256(original).hexdigest()}]}
   with self.assertRaisesRegex(ValueError,'Missing'): assets.verify(root,lock)
   path.write_bytes(original[:-1])
   with self.assertRaisesRegex(ValueError,'size'): assets.verify(root,lock)
   path.write_bytes(b'x'*len(original))
   with self.assertRaisesRegex(ValueError,'hash'): assets.verify(root,lock)
   path.write_bytes(original); assets.verify(root,lock)
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); (root/'outside').write_bytes(b'x'); (root/'fixed').symlink_to(root/'outside')
   with self.assertRaisesRegex(ValueError,'Missing'): assets.verify(root,{'files':[{'name':'fixed','size':1,'sha256':hashlib.sha256(b'x').hexdigest()}]})

 def test_archive_members_and_hashes(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'assets.zip'; data=b'synthetic runtime'; lock={'files':[{'name':'fixed','size':len(data),'sha256':hashlib.sha256(data).hexdigest()}]}
   with zipfile.ZipFile(path,'w') as archive: archive.writestr('fixed',data)
   assets.verify_archive(path,lock)
   with zipfile.ZipFile(path,'w') as archive: archive.writestr('fixed',b'x'*len(data))
   with self.assertRaisesRegex(ValueError,'hash'): assets.verify_archive(path,lock)
   with zipfile.ZipFile(path,'w') as archive: archive.writestr('fixed',data);archive.writestr('extra',b'x')
   with self.assertRaisesRegex(ValueError,'Unexpected'): assets.verify_archive(path,lock)
