"""
Markdown to HTML parser as part of thebrainrot.blog written by Luis Schuimer
Entirely thought out, written and debugged by a human
"""

from __future__ import annotations

from os import path
import re
from typing import Union, Tuple
from dataclasses import dataclass, field

from thebrainrot_blog.backend.markdown_handler.handler_config import (
    piece_types,
    piece_seqences,
    styling_types,
    data_types,
    multiline_styling_pieces
)
from thebrainrot_blog.utils import index_offset

class piece:
    def __init__(self,
        style_type: piece_types,
        index: Union[Tuple[int, int], None] = None,
        data: dict[data_types, Union[str, int, bool]] = dict()
    ):
        self.style_type = style_type                            # style type used in piece
        self.index = index                                      # indexes used (inside line.content) (when global piece -> None)
        self.data = data                                        # data specific to the styling piece

class line:
    def __init__(self,
        content: str = "",
        article_line: int = 0
    ):
        self.content: str = content                             # content of line (later without styling seq)
        self.article_line: int = article_line                   # line count inside parent article
        self.data: dict[data_types, Union[str, int]] = dict()   # additional data the line can hold (eg. task check)
        self.styling: dict[styling_types, list[piece]] = {      # all styling options used in the line (holds piece class)
            styling_types.GLOBAL: list(),
            styling_types.SPECIFIC: list(),
        }

    def delete_indexes_from_content(self, *indexes: Tuple[int,int]) -> None:
        "Delete multiple styleing seq's from the lines content -> offsetting previous styling indexes"
        for index in indexes: 
            for styling_type in self.styling[styling_types.SPECIFIC]:
                if styling_type.index is None: continue
                styling_type.index = index_offset(styling_type.index, indexes=[index])

            self.content = self.content[:index[0]] + self.content[index[1]:]

    def append_styling_piece(self, 
            piece_type: piece_types, 
            index: Union[Tuple[int, int], None] = None, 
            data: dict[data_types, Union[str, int, bool]] = dict()) -> bool:
        "Append a new styling piece to a part of line content"
        if piece_type in piece_seqences[styling_types.GLOBAL].keys():
            self.styling[styling_types.GLOBAL].append(piece(style_type=piece_type, data=data))
            return True
        else:
            if index is not None:
                self.styling[styling_types.SPECIFIC].append(piece(
                    style_type=piece_type,
                    index=index,
                    data=data
                ))
                return True
            return False

    def invalid_global_styling_sequences(self) -> list[Union[piece_types, None]]:
        "Looks at previous styling sequences used and evaluates which styling types are not further usable in a line"
        for styling_type in [elem.style_type for elem in self.styling[styling_types.GLOBAL]]:
            match styling_type:
                case piece_types.TITLE | piece_types.TASK | piece_types.HORIZONTAL_RULES:
                    return [
                        piece_types.TITLE,
                        piece_types.BLOCKQUOTE,
                        piece_types.BULLET,
                        piece_types.TASK,
                        piece_types.HORIZONTAL_RULES
                    ]

                case _: continue
        return [] if len(self.styling[styling_types.GLOBAL]) == 0 else [piece_types.HORIZONTAL_RULES]

"node for the article tree"
@dataclass
class tree_node:
    parent: Union[tree_node, None] = None                   # pointer reference to parent node
    styling_type: Union[piece_types, None] = None           # Multiline styling type represented
    start_index: int = 0                                    # index where the multiline object starts
    end_index: Union[int, None] = None                      # index where multiline object ends (if not none -> tree node closed)
    indexes: list[int] = field(default_factory=list[int])    # list of all indexes

    # Can be a further line or tree node
    child_nodes: list['tree_node'] = field(default_factory=list['tree_node'])
    child_lines: dict[int, line] = field(default_factory= dict[int, line])

    def get_child_node(self, curr_line_count: int, styling_type: piece_types, find_only_closed: bool = False) -> Tuple[data_types, Union['tree_node', None]]:
        "Finds a specified child node based on its style type and if it is open or not"
        for child in [node for node in self.child_nodes
                if node.start_index < curr_line_count and node.end_index is (not None if find_only_closed else None)
                and styling_type == node.styling_type
            ]:
            if child.end_index is not None and child.end_index >= curr_line_count: continue
            return (data_types.NODE, child)
        return (data_types.NONE, None)

    def search_in_tree(self, to_find_index: int, path: list[piece_types] | None = None) -> tuple[line | None, list[piece_types]]:
        "Finds a node in a given tree node with index"
        current_path = (path or []) + ([self.styling_type] if self.styling_type is not None else [])
        if (found_line := self.child_lines.get(to_find_index)) is not None:
            return found_line, current_path
        for node in self.child_nodes:
            if to_find_index not in node.indexes: continue
            child_search = node.search_in_tree(
                to_find_index=to_find_index,
                path=current_path,
            )
            if child_search[0] is not None: return child_search
        return None, []

    def add_node(self, path: tree_node, node_styling_type: piece_types, node_start_index: int) -> tree_node:
        "Add a new child node to tree node"
        path.child_nodes.append(tree_node(
            styling_type=node_styling_type,
            start_index=node_start_index,
            parent=path
        ))
        return path.child_nodes[-1]

    def add_index(self, curr_line_index: int) -> None:
        "Add index that is saved within the node itself or within child nodes"
        if curr_line_index not in self.indexes:
            self.indexes.append(curr_line_index)

@dataclass
class article:
    "line tree construct"
    article_tree: tree_node = field(default_factory=tree_node)                  # article tree structure as specified in tree node class
    line_count: int = field(default=0)                                          # total line count
    reference_links: dict[str, piece] = field(default_factory=dict[str, piece]) # all reference links that can exist in an article (urls or document links)

    def close_unused_tree_nodes(self, curr_line_count: int, path: Union[tree_node, None] = None) -> bool:
        "Close all open tree nodes where no current line was appended"
        for node in (path if path is not None else self.article_tree).child_nodes: 
            if node.parent is None or node.end_index is not None: continue

            if curr_line_count not in node.indexes: node.end_index = node.indexes[-1]
            self.close_unused_tree_nodes(curr_line_count=curr_line_count, path=node)

        return True

    def reference_link_exists(self, reference: str) -> bool: return reference in self.reference_links.keys()

def construct_line(line_content: str, current_article: article = article(), article_line: int = 0) -> line:
    "parses the given line content and creates a line class"
    current_line: line = line(article_line=article_line)

    current_line_content_list: list[str] = line_content.split()
    whitespaces: int = 0
    for seq in re.split(r"(\s+)", line_content):
        # Set value to detect if no styling pattern matches
        seq_valid = False
        if len(seq) == 0: continue
        if seq.count(" ") != 0: whitespaces += seq.count(" "); continue

        for current_styling_pattern in piece_seqences[styling_types.GLOBAL]:
            # If styling is locked, continue to next
            if current_styling_pattern in current_line.invalid_global_styling_sequences(): continue
            found_pattern = re.search(piece_seqences[styling_types.GLOBAL][current_styling_pattern], seq)
            if not found_pattern: continue 

            seq_valid = True
            current_line_content_list.pop(0)

            match current_styling_pattern:
                case piece_types.BLOCKQUOTE: current_line.append_styling_piece(piece_type=piece_types.BLOCKQUOTE, data={data_types.DEEPNESS: len(seq)})
                case piece_types.TITLE: current_line.append_styling_piece(piece_type=piece_types.TITLE, data={data_types.TITLE_SIZE: len(seq)})
                case piece_types.BULLET: current_line.append_styling_piece(piece_type=piece_types.BULLET, data={data_types.HAS_TASK: False, data_types.DEEPNESS: whitespaces // 2 +1})

                case _: current_line.append_styling_piece(piece_type=current_styling_pattern)
            break

        # If no valid pattern found: stop searching global styling
        if seq_valid: whitespaces = -1 # because styling types require one whitespace after
        else: break

    current_line.content = " ".join(current_line_content_list)

    # Specific styling detection
    def handle_new_styling_piece(
            current_styling_pattern: piece_types, 
            styling_indexes: Tuple[int,int],
            styling_data: dict[data_types, Union[str, int, bool]] = {},
            delete_indexes: bool = False,
            prev_seq: Union[list[Tuple[int,int]], None] = None,
            indexes_to_delete: Union[list[Tuple[int,int]], None] = None,
        ) -> list[Tuple[int,int]]:
        "Handle a new styling piece (to reduce code repretition)"

        current_line.append_styling_piece(
            piece_type=current_styling_pattern,
            index=(styling_indexes[0], styling_indexes[1]),
            data=styling_data
        )

        if delete_indexes and indexes_to_delete is not None and prev_seq is not None:
            for index in indexes_to_delete: 
                prev_seq.append(index_offset((index[0], index[1]), indexes=prev_seq))
                current_line.delete_indexes_from_content(prev_seq[-1])

            return prev_seq
        return []

    for current_styling_pattern in piece_seqences[styling_types.SPECIFIC]:
        matches: list[re.Match[str]] = [match for match in re.finditer(piece_seqences[styling_types.SPECIFIC][current_styling_pattern], current_line.content)]
        if not matches: continue

        match current_styling_pattern:
            # If url type seen continue with only adding a styling type to it
            case piece_types.URL:
                for match in matches:
                    handle_new_styling_piece(
                        current_styling_pattern=current_styling_pattern,
                        styling_indexes=(match.start(), match.end()-1),
                    )
                continue

            # If title id (like {#test}) is seen continue with this
            case piece_types.TITLE_ID:
                for styling_type in current_line.styling[styling_types.GLOBAL]:
                    if styling_type.style_type is piece_types.TITLE: 
                        styling_type.data[data_types.REFERENCE] = matches[0].group(1)

                        current_article.reference_links[matches[0].group(1)] = styling_type

                        current_line.delete_indexes_from_content(
                            (matches[0].start(), matches[0].end() +1), # +1 because of whitespace char
                        )
                continue

            #! Temporary relocation of task list detection to this spot
            case piece_types.TASK:
                for styling_type in current_line.styling[styling_types.GLOBAL]:
                    if styling_type.style_type is piece_types.BULLET and not styling_type.data[data_types.HAS_TASK]:
                        styling_type.data[data_types.HAS_TASK], styling_type.data[data_types.CHECKED] = True, matches[0].group(1) == "x"

                        current_line.delete_indexes_from_content(
                            (matches[0].start(), matches[0].end())
                        )
                continue

            case piece_types.HREF:
                prev_seq: list[Tuple[int,int]] = list()
                for match in matches:
                    if not current_article.reference_link_exists(reference=(reference := match.group(4))) and reference[0] == "#": continue
                    
                    prev_seq = handle_new_styling_piece(
                        current_styling_pattern=current_styling_pattern,
                        styling_indexes=(match.start(2), match.end(2) -1),
                        styling_data={data_types.REFERENCE: reference},
                        delete_indexes=True,
                        prev_seq=prev_seq,
                        indexes_to_delete=[(match.start(1), match.end(1)), (match.start(3), match.end(3))],
                    )
                continue

            case _:
                prev_seq: list[Tuple[int, int]] = list()
                for group in [(matches[i-1], matches[i]) for i in range(1, len(matches), 2)]:
                    prev_seq = handle_new_styling_piece(
                        current_styling_pattern=current_styling_pattern,
                        styling_indexes=(
                            (styling_index1 := index_offset((group[0].start(), group[0].end()), indexes=prev_seq))[0], 
                            index_offset((group[1].start(), group[1].end()), indexes=prev_seq + [styling_index1])[0] -1
                            ),      
                        delete_indexes=True,
                        prev_seq=prev_seq,
                        indexes_to_delete=[(group[0].start(), group[0].end()), (group[1].start(), group[1].end())]
                    )
                continue

    return current_line

def parse(markdown_article_path: str) -> article | None:
    "parses the given markdown file and converts it into an article class"
    current_article: article = article()
    if not path.isfile(markdown_article_path): return None

    with open(markdown_article_path, encoding="utf8", mode="r") as article_file:
        markdown_file: list[str] = [line_content.replace("\n", "") for line_content in article_file]

    for count, current_line in enumerate(markdown_file): 
        constructed_line = construct_line(line_content=current_line, current_article=current_article, article_line=count)

        curr_path: tree_node = current_article.article_tree

        for applied_multiline_styling in [styling for styling in constructed_line.styling[styling_types.GLOBAL] if styling.style_type in multiline_styling_pieces]:
            for _ in range(applied_multiline_styling.data.get(data_types.DEEPNESS)): # type: ignore because all multiline styling types must have deepness (always int)
                child = curr_path.get_child_node(curr_line_count=count, styling_type=applied_multiline_styling.style_type)

                # match child type
                match child[0]:
                    case data_types.NODE: curr_path = child[1] # type: ignore because child[1] and child[0] have relationship
                    case data_types.NONE: curr_path = current_article.article_tree.add_node(path=curr_path, node_start_index=count, node_styling_type=applied_multiline_styling.style_type)
                    case _: pass

                curr_path.add_index(curr_line_index=count)

        curr_path.child_lines[count] = constructed_line
        current_article.line_count = count + 1

        current_article.close_unused_tree_nodes(curr_line_count=count)

    return current_article

if __name__ == "__main__":
    out = parse(markdown_article_path="README.md")
    print(out)
    #print(tree_node(
    #            styling_type=piece_types.BOLD, 
    #            indexes=[0,1,2],
    #            child_nodes=[tree_node(styling_type=piece_types.BULLET, indexes=[2], child_lines={2: line(article_line=2)})],
    #            child_lines={0: line(article_line=0), 1: line(article_line=1)}).search_in_tree(to_find_index=2))