from typing import Union, Tuple

from thebrainrot_blog.backend.markdown_handler.parse_markdown import (
    parse, 
    article,
    line,
    tree_node
)
from thebrainrot_blog.backend.markdown_handler.handler_config import (
    piece_styles,
    piece_types,
    styling_types,
    data_types
)

def construct_line(parsed_line: line) -> str:
    line_out: str = str()

    return line_out



def render(markdown_path: str) -> None | str:
    html_out: str = str()

    parser_out: Union[article, None] = parse(markdown_article_path=markdown_path)
    if parser_out is None: return parser_out

    open_styles: dict[styling_types, list[Tuple[piece_types, int]]] = {
        styling_types.GLOBAL: list(),
        styling_types.SPECIFIC: list()
    }

    for line_count in range(parser_out.line_count):
        parsed_line = parser_out.article_tree.search_in_tree(to_find_index=line_count)
        if not parsed_line[0]: continue
        print(parsed_line[0].content)
        print(parsed_line[1])

        html_out += construct_line(parsed_line=parsed_line[0])

    return html_out