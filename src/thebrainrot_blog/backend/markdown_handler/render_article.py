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
    line_out: str = parsed_line.content

    return f"<p>{line_out}</p>"

def render(markdown_path: str) -> None | str:
    html_out: str = str()

    parser_out: Union[article, None] = parse(markdown_article_path=markdown_path)
    if parser_out is None: return parser_out

    open_multiline_styles: list[piece_types] = list()

    for line_count in range(parser_out.line_count):
        parsed_line, this_open_styles = parser_out.article_tree.search_in_tree(to_find_index=line_count)
        print(this_open_styles)
        if parsed_line is None: continue

        # Closing multiline styles
        for to_be_closed in [style for style in open_multiline_styles if style not in this_open_styles]:
            html_out += f"</{piece_styles[styling_types.MULTILINE][to_be_closed][0][0]}>" # Take html tag for first option (because options are irrelevant)
            open_multiline_styles.remove(to_be_closed)

        # Open multiline styles
        for to_be_opened in [style for style in this_open_styles if style not in open_multiline_styles]:
            html_piece_tag: str = piece_styles[styling_types.MULTILINE][to_be_opened][0][0]
            html_piece_styling: str | None= piece_styles[styling_types.MULTILINE][to_be_opened][0][1]

            html_out += f"<{html_piece_tag} class='{html_piece_styling if html_piece_styling is not None else ""}'>" # Only take first because no multline styling has options
            open_multiline_styles.append(to_be_opened)

        html_out += construct_line(parsed_line=parsed_line)

    # Close all open multiline styles
    for to_be_closed in open_multiline_styles: html_out += f"</{piece_styles[styling_types.MULTILINE][to_be_closed][0][0]}>"; open_multiline_styles.remove(to_be_closed)

    print(html_out)
    return html_out

render("./test.md")