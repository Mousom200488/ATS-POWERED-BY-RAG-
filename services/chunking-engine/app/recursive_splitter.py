from app.tokenizer import encode, decode


SEPARATORS = [
    "\n\n",
    "\n",
    ". ",
    "? ",
    "! ",
    "; ",
    ", ",
    " "
]


def recursive_split(text, max_tokens):

    if len(encode(text)) <= max_tokens:

        return [text.strip()] if text.strip() else []

    for separator in SEPARATORS:

        parts = text.split(separator)

        if len(parts) <= 1:
            continue

        result = []

        for index, part in enumerate(parts):

            if index < len(parts) - 1:
                part += separator

            result.extend(
                recursive_split(part, max_tokens)
            )

        return result

    token_ids = encode(text)

    return [

        decode(token_ids[i:i + max_tokens]).strip()

        for i in range(0, len(token_ids), max_tokens)

    ]


def pack_fragments(fragments, target, maximum):

    chunks = []
    current = ""

    for fragment in fragments:

        candidate = (
            current + "\n" + fragment
            if current else fragment
        )

        if current and len(encode(candidate)) > target:

            chunks.append(current.strip())
            current = fragment

        else:

            current = candidate

        if len(encode(current)) > maximum:

            chunks.extend(
                recursive_split(current, maximum)
            )

            current = ""

    if current.strip():

        chunks.append(current.strip())

    return chunks


def add_overlap(chunks, overlap, maximum):

    if overlap <= 0 or len(chunks) < 2:

        return chunks

    result = [chunks[0]]

    for previous, current in zip(
        chunks,
        chunks[1:]
    ):

        previous_tokens = encode(previous)
        current_tokens = encode(current)

        available = maximum - len(current_tokens)

        prefix = previous_tokens[-min(overlap, max(0, available)):]

        combined = decode(
            prefix + current_tokens
        ).strip()

        result.append(combined)

    return result


def enforce_minimum(chunks, minimum, maximum):

    if len(chunks) < 2:
        return chunks

    result = chunks[:]

    index = len(result) - 1

    while index > 0:

        if len(encode(result[index])) < minimum:

            merged = (
                result[index - 1]
                + "\n"
                + result[index]
            )

            if len(encode(merged)) <= maximum:

                result[index - 1] = merged

                result.pop(index)

        index -= 1

    return result