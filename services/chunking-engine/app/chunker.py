import re


class RecursiveChunker:

    def __init__(
        self,
        tokenizer,
        target_size=400,
        overlap=60,
        min_size=80,
        max_size=600
    ):

        self.tokenizer = tokenizer

        self.target_size = target_size
        self.overlap = overlap
        self.min_size = min_size
        self.max_size = max_size

        if not (
            0 < overlap < target_size <= max_size
        ):
            raise ValueError("Invalid chunk configuration")

    def split_sentences(self, text):

        return [
            sentence.strip()
            for sentence in re.split(
                r"(?<=[.!?])\s+",
                text
            )
            if sentence.strip()
        ]

    def split_paragraphs(self, text):

        return [
            paragraph.strip()
            for paragraph in re.split(
                r"\n\s*\n",
                text
            )
            if paragraph.strip()
        ]

    def recursive_split(self, text):

        paragraphs = self.split_paragraphs(text)

        units = []

        for paragraph in paragraphs:

            if self.tokenizer.count_tokens(
                paragraph
            ) <= self.max_size:

                units.append(paragraph)
                continue

            sentences = self.split_sentences(
                paragraph
            )

            for sentence in sentences:

                tokens = self.tokenizer.encode(
                    sentence
                )

                if len(tokens) <= self.max_size:

                    units.append(sentence)

                else:

                    for start in range(
                        0,
                        len(tokens),
                        self.max_size
                    ):

                        part = tokens[
                            start:start + self.max_size
                        ]

                        units.append(
                            self.tokenizer.decode(part)
                        )

        return units

    def chunk_section(self, text):

        units = self.recursive_split(text)

        chunks = []
        current_tokens = []

        for unit in units:

            unit_tokens = self.tokenizer.encode(unit)

            if not unit_tokens:
                continue

            # Split an oversized unit into bounded pieces.
            pieces = [
                unit_tokens[i:i + self.max_size]
                for i in range(
                    0,
                    len(unit_tokens),
                    self.max_size
                )
            ]

            for piece in pieces:

                if (
                    current_tokens
                    and len(current_tokens) + len(piece)
                    > self.target_size
                ):

                    chunks.append(
                        self.tokenizer.decode(
                            current_tokens
                        )
                    )

                    overlap_tokens = current_tokens[
                        -self.overlap:
                    ]

                    current_tokens = list(
                        overlap_tokens
                    )

                if (
                    len(current_tokens) + len(piece)
                    > self.max_size
                ):

                    chunks.append(
                        self.tokenizer.decode(
                            current_tokens
                        )
                    )

                    current_tokens = []

                current_tokens.extend(piece)

        if current_tokens:

            final_chunk = self.tokenizer.decode(
                current_tokens
            )

            if (
                chunks
                and len(current_tokens) < self.min_size
                and len(self.tokenizer.encode(chunks[-1]))
                    + len(current_tokens)
                    - self.overlap <= self.max_size
            ):

                previous_tokens = self.tokenizer.encode(
                    chunks[-1]
                )

                combined = previous_tokens + current_tokens[
                    self.overlap:
                ]

                chunks[-1] = self.tokenizer.decode(
                    combined
                )

            else:

                chunks.append(final_chunk)

        return [
            chunk for chunk in chunks
            if chunk.strip()
        ]