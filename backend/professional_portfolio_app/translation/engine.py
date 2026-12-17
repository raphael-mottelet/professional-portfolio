"""Moteur de traduction hors ligne : modèles libres d'Argos Translate, exécutés par CTranslate2."""
import json
import logging
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)


class ModelMissing(Exception):
    """Le modèle n'a pas été téléchargé : voir la commande download_translation_models."""


class SentencePieceTokenizer:
    def __init__(self, path):
        import sentencepiece
        self.processor = sentencepiece.SentencePieceProcessor(model_file=str(path))

    def encode(self, text):
        return self.processor.encode(text, out_type=str)

    def decode(self, tokens):
        return self.processor.decode_pieces(tokens).replace('▁', ' ')


class BPETokenizer:
    """Second format possible des modèles d'Argos Translate."""

    def __init__(self, path, source, target):
        from sacremoses import MosesDetokenizer, MosesPunctNormalizer, MosesTokenizer
        from subword_nmt.apply_bpe import BPE
        self.normalizer = MosesPunctNormalizer(source)
        self.tokenizer = MosesTokenizer(source)
        self.detokenizer = MosesDetokenizer(target)
        with open(path, encoding='utf-8') as codes:
            self.bpe = BPE(codes)

    def encode(self, text):
        return self.bpe.segment_tokens(self.tokenizer.tokenize(self.normalizer.normalize(text), escape=False))

    def decode(self, tokens):
        return self.detokenizer.detokenize(' '.join(tokens).replace('@@ ', '').split(' '))


def model_folder(source, target):
    return Path(settings.TRANSLATION_MODELS_DIR, f'{source}_{target}')


def is_available(source, target):
    return (model_folder(source, target) / 'model' / 'model.bin').is_file()


@lru_cache(maxsize=2)
def _load(source, target):
    if not is_available(source, target):
        raise ModelMissing(f'Modèle {source} → {target} absent.')
    import ctranslate2
    folder = model_folder(source, target)
    if (folder / 'sentencepiece.model').is_file():
        tokenizer = SentencePieceTokenizer(folder / 'sentencepiece.model')
    else:
        tokenizer = BPETokenizer(folder / 'bpe.model', source, target)
    metadata = json.loads((folder / 'metadata.json').read_text(encoding='utf-8')) if (folder / 'metadata.json').is_file() else {}
    translator = ctranslate2.Translator(str(folder / 'model'), device='cpu', compute_type='auto', intra_threads=2)
    return translator, tokenizer, metadata.get('target_prefix', '')


def split_sentences(line):
    """Le modèle traduit phrase par phrase."""
    return [part for part in re.split(r'(?<=[.!?…])\s+(?=[A-ZÀ-ÖØ-Þ0-9«"])', line.strip()) if part]


def translate(text, source, target):
    if not is_available(source, target):
        raise ModelMissing(f'Modèle {source} → {target} absent.')
    translator, tokenizer, prefix = _load(source, target)
    lines = []
    # Les retours à la ligne séparent les paragraphes affichés sur le site : ils sont conservés.
    for line in text.splitlines():
        sentences = split_sentences(line)
        if not sentences:
            lines.append('')
            continue
        results = translator.translate_batch(
            [tokenizer.encode(sentence) for sentence in sentences],
            target_prefix=[[prefix]] * len(sentences) if prefix else None,
            beam_size=4,
            length_penalty=0.2,
            replace_unknowns=True,
            max_decoding_length=512,
        )
        translated = []
        for result in results:
            output = tokenizer.decode(result.hypotheses[0])
            if prefix and output.startswith(prefix):
                output = output[len(prefix):]
            translated.append(output.strip())
        lines.append(' '.join(translated))
    return '\n'.join(lines)
