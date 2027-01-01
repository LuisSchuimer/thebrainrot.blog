from typing import Union

from thebrainrot_blog.backend.markdown_handler.parse_markdown import (
    parse, 
    article,
    line
)
from thebrainrot_blog.backend.markdown_handler.handler_config import (
    piece_styles,
    piece_types,
    styling_types
)
from thebrainrot_blog.utils import compare_styling_lists

#! Potential rewrite if required
def update_specific_style_indexes(lens_added: list[tuple[int, int]], parsed_line: line) -> line:
    for styling in parsed_line.styling[styling_types.SPECIFIC]:
        if styling.index is None: continue
        for added in lens_added:
            if styling.index[0] >= added[0]: styling.index = (styling.index[0] + added[1], styling.index[1] + added[1])

    return parsed_line

def construct_line(parsed_line: line) -> str:
    open_global_styles: list[str] = list()
    line_out: str = str()

    for global_styling in [
            styling for styling in parsed_line.styling[styling_types.GLOBAL] 
            if styling.style_type in piece_styles[styling_types.GLOBAL].keys()
        ]:
        for html_tag, styling_class, condition in piece_styles[styling_types.GLOBAL][global_styling.style_type]:
            if not condition or global_styling.data.get(condition[0], 0) == condition[1]: 
                line_out += f"<{html_tag} class='{styling_class if styling_class else ""}'>"
                open_global_styles.append(html_tag)
                break

    line_content: str = parsed_line.content
    for specific_styling in [
            styling for styling in parsed_line.styling[styling_types.SPECIFIC]
            if styling.style_type in piece_styles[styling_types.SPECIFIC].keys()
        ]:
        if specific_styling.index is None: continue

        for html_tag, styling_class, condition in piece_styles[styling_types.SPECIFIC][specific_styling.style_type]:
            if not condition or specific_styling.data.get(condition[0]) == condition[1]:
                opening_html_tag: str = f"<{html_tag} class='{styling_class if styling_class else ""}'>"
                closing_html_tag: str = f"</{html_tag}>"

                line_content = line_content[:specific_styling.index[0]] + opening_html_tag + line_content[specific_styling.index[0]:]

                parsed_line = update_specific_style_indexes(lens_added=[
                    (specific_styling.index[0], len(opening_html_tag)),
                ], parsed_line=parsed_line)

                line_content = line_content[:specific_styling.index[1]+1] + closing_html_tag + line_content[specific_styling.index[1]+1:]

                parsed_line = update_specific_style_indexes(lens_added=[
                    (specific_styling.index[1], len(closing_html_tag))
                ], parsed_line=parsed_line)

    line_out += line_content
    for open_html_tag in open_global_styles: line_out += f"</{open_html_tag}>"
    return f"<p>{line_out}</p> \n"

def render(markdown_path: str) -> str:
    html_out: str = str()

    parser_out: Union[article, None] = parse(markdown_article_path=markdown_path)
    if parser_out is None: return ""

    open_multiline_styles: list[piece_types] = list()

    for line_count in range(parser_out.line_count):
        parsed_line, this_open_styles = parser_out.article_tree.search_in_tree(to_find_index=line_count)
        if parsed_line is None: continue

        # Closing multiline styles
        for to_be_closed in compare_styling_lists(first=this_open_styles, second=open_multiline_styles, absend_in_first=True):
            html_out += f"</{piece_styles[styling_types.MULTILINE][to_be_closed][0][0]}> \n" # Take html tag for first option (because options are irrelevant)
            open_multiline_styles.remove(to_be_closed)

        # Open multiline styles
        for to_be_opened in compare_styling_lists(first=this_open_styles, second=open_multiline_styles, absend_in_second=True):
            html_piece_tag: str = piece_styles[styling_types.MULTILINE][to_be_opened][0][0]
            html_piece_styling: str | None= piece_styles[styling_types.MULTILINE][to_be_opened][0][1]

            html_out += f"<{html_piece_tag} class='{html_piece_styling if html_piece_styling is not None else ""}'> \n" # Only take first because no multline styling has options
            open_multiline_styles.append(to_be_opened)

        html_out += construct_line(parsed_line=parsed_line)

    # Close all open multiline styles
    for to_be_closed in open_multiline_styles: html_out += f"</{piece_styles[styling_types.MULTILINE][to_be_closed][0][0]}> \n"; open_multiline_styles.remove(to_be_closed)

    print(html_out)
    return html_out

if __name__ == "__main__":
    open("./src/thebrainrot_blog/templates/posts/test.html","w").write(render("./test.md"))