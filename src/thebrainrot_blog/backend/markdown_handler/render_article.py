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

    open_global_styles: list[piece_types] = list()

    for line_count in range(parser_out.line_count):
        parsed_line, this_open_styles = parser_out.article_tree.search_in_tree(to_find_index=line_count)
        if parsed_line is None: continue

        # Closing multiline styles
        for to_be_closed in [style for style in this_open_styles if style not in open_global_styles]:
            html_out += f"</{piece_styles[styling_types.MULTILINE][to_be_closed][0][0]}>" # Take html tag for first option (because options are irrelevant)
        # Open multiline styles
        for to_be_opened in [style for style in open_global_styles if style not in this_open_styles]:
            html_out += f"<{piece_styles[styling_types.MULTILINE][to_be_opened][0][0]} class='{piece_styles[styling_types.GLOBAL][to_be_opened][0][1]}'>" # Only take first because no multline styling has options

        html_out += construct_line(parsed_line=parsed_line)

    print(html_out)
    return html_out