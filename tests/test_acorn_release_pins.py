"""Keep Acorn's source and image on the same immutable release."""
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / 'clusters/home'


def manifest(name):
    return yaml.safe_load((HOME / name).read_text())


class AcornReleasePinsTests(unittest.TestCase):
    def test_source_and_active_image_use_the_same_exact_commit(self):
        source = manifest('acorn-care-bot-source.yaml')
        active = manifest('acorn-care-bot.yaml')
        commit = source['spec']['ref']['commit']
        self.assertRegex(commit, r'^[0-9a-f]{40}$')
        self.assertEqual(source['spec']['ref'], {'commit': commit})
        images = active['spec']['images']
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0]['name'], 'ghcr.io/lionzxyorg/acorn-care-bot')
        self.assertEqual(images[0]['newTag'], 'sha-' + commit)
        self.assertRegex(images[0]['digest'], r'^sha256:[0-9a-f]{64}$')

    def test_suspended_suite_keeps_the_matching_immutable_image(self):
        active = manifest('acorn-care-bot.yaml')
        suite = manifest('telegram-bot-suite.yaml')
        self.assertIs(suite['spec']['suspend'], True)
        image = active['spec']['images'][0]
        reference = image['name'] + ':' + image['newTag'] + '@' + image['digest']
        patch = yaml.safe_load(suite['spec']['patches'][0]['patch'])
        self.assertEqual(patch['spec']['values']['image'], reference)

    def test_only_the_standalone_scheduler_is_active(self):
        active = manifest('acorn-care-bot.yaml')
        self.assertIs(active['spec']['suspend'], False)
        self.assertEqual(active['spec']['path'], './deploy/standalone')
        self.assertEqual(active['spec']['sourceRef'],
                         {'kind': 'GitRepository', 'name': 'acorn-care-bot'})
        self.assertEqual(active['spec']['targetNamespace'], 'acorn-care-bot')
        self.assertEqual(active['spec']['deletionPolicy'], 'Orphan')
        self.assertEqual(active['spec']['dependsOn'],
                         [{'name': 'infra-namespaces'}, {'name': 'cluster-secrets'}])

    def test_source_fetches_deployment_files_without_private_submodules(self):
        source = manifest('acorn-care-bot-source.yaml')
        self.assertEqual(source['spec']['url'],
                         'https://github.com/LionZXYOrg/acorn-care-bot')
        self.assertNotEqual(source['spec'].get('recurseSubmodules'), True)
        self.assertIn('!/deploy', source['spec']['ignore'])
        self.assertIn('!/charts', source['spec']['ignore'])


if __name__ == '__main__':
    unittest.main()
