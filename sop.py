"""Convert (value, mask) implicants to readable SOP text."""


def sop_string(cover, names="ABC"):
    if not cover:
        return "0"
    terms = []
    for value, mask in cover:
        literals = []
        for bit in reversed(range(len(names))):
            if (mask >> bit) & 1:
                continue
            literals.append(names[len(names) - 1 - bit] + ("'" if not ((value >> bit) & 1) else ""))
        terms.append("".join(literals) if literals else "1")
    return " + ".join(terms)


if __name__ == "__main__":
    print(sop_string([(0, 4), (0, 2)]))
