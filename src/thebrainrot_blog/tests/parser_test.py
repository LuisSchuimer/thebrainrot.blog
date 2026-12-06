import unittest
from typing import Tuple, Union
from thebrainrot_blog.backend.markdown_handler.parse_markdown import (
    parse, 
    construct_line, 
    line, 
    piece,
    article,
    tree_node
)
from thebrainrot_blog.backend.markdown_handler.handler_config import (
    piece_types, 
    styling_types, 
    data_types
)

from thebrainrot_blog.utils import index_offset

class ParserTester(unittest.TestCase):
    def shortDescription(self):
        # Turn of stupid short descriptions of tests
        return None

    # Basic .md file handling checks
    def test_invalid_file(self): self.assertIs(parse("./"), None)
    def test_valid_file(self): self.assertIsNot(parse("./README.md"), None)

    # global styling translation checks
    def test_global_styling(self):
        """
        Tests the parser to correctly detect global styling patterns and to 
        proberly append those to the styling list and remove them out of the content
        """

        # input_content, output_content : expected detected global piece types (in order)
        styling_tests: dict[Tuple[str, str], list[piece_types]] = {
            ("- Test", "Test"): [piece_types.BULLET],
            ("- [x] Test", "Test"): [piece_types.BULLET],
            ("- [ ] Test", "Test"): [piece_types.BULLET],
            ("# Test", "Test"): [piece_types.TITLE],
            ("# > - Test", "> - Test"): [piece_types.TITLE],
            ("> ## > - Test", "> - Test"): [piece_types.BLOCKQUOTE, piece_types.TITLE],
            ("- ### > - Test", "> - Test"): [piece_types.BULLET, piece_types.TITLE],
            ("- ### Test", "Test"): [piece_types.BULLET, piece_types.TITLE],
            ("#### -Test", "-Test"): [piece_types.TITLE],
            ("> # Test", "Test"): [ piece_types.BLOCKQUOTE, piece_types.TITLE],
            (">> - ## Test", "Test"): [piece_types.BLOCKQUOTE, piece_types.BULLET, piece_types.TITLE],
            ("*** ", ""): [piece_types.HORIZONTAL_RULES],
            ("> ***", "***"): [piece_types.BLOCKQUOTE]
        }

        for content, expected_styling_pieces in styling_tests.items():
            out = construct_line(content[0])
            out_styling: list[piece_types] = [elem.style_type for elem in out.styling[styling_types.GLOBAL]]

            self.assertEqual(out.content, content[1], "Content expected and output mismatch")
            for i, styling_piece in enumerate(expected_styling_pieces):
                self.assertEqual(out_styling[i], styling_piece, "Global styling type mismatch between expected and output")
            self.assertIs(len(out_styling), len(styling_tests[content]), "Number of global styling mismatch between expected and output")

    def test_specific_styling(self):
        """
        Test the detection of specific styling types and deletion of required 
        detection patterns. Additionally it checks if indexes of start and end of styling is correct
        """

        #! More tests
        styling_tests: dict[Tuple[str, str], list[dict[str, Union[piece_types, Tuple[int, int]]]]] = {
            ("**This is** a test", "This is a test"): [
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (0,6)
                }
            ],
            ("**ToDo List**", "ToDo List"): [
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (0,8)
                }
            ],
            ("**Tests** are very **important** for *software*", "Tests are very important for software"): [
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (0,4),
                },
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (15,23)
                },
                {
                    "styling_piece": piece_types.ITALIC,
                    "index": (29,36)
                }
            ],
            ("Tests are ~~not~~ ==important==", "Tests are not important"): [
                {
                    "styling_piece": piece_types.STRIKETHROUGH,
                    "index": (10,12)
                },
                {
                    "styling_piece": piece_types.HIGHLIGHT,
                    "index": (14,22)
                }
            ],
            ("**hello from** https://google.com", "hello from https://google.com"): [
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (0,9)
                },
                {
                    "styling_piece": piece_types.URL,
                    "index": (11,28)
                }
            ],
            ("**hello from** [test link](https://google.com)", "hello from test link"): [
                {
                    "styling_piece": piece_types.BOLD,
                    "index": (0,9)
                },
                {
                    "styling_piece": piece_types.HREF,
                    "index": (11,19)
                }
            ]
        }

        for content, expected_pieces in styling_tests.items():
            out = construct_line(line_content=content[0])

            self.assertEqual(out.content, content[1], "Content mismatch between out and expected")
            self.assertIs(len(out.styling[styling_types.SPECIFIC]), len(expected_pieces), f"Number of styles mismatch")
            for i, styling_piece in enumerate(out.styling[styling_types.SPECIFIC]):
                self.assertEqual(expected_pieces[i]["styling_piece"], styling_piece.style_type, "Specific styling type mismatch")
                self.assertEqual(expected_pieces[i]["index"], styling_piece.index, "Specific styling index mismatch")

    def test_piece_data(self):
        """
        Tests if the parser correctly identifies and saves piece data correctly
        """

        # (Content, type of used styling for test, styling type), data for detected style
        test_cases: dict[Tuple[str, styling_types, piece_types], dict[data_types, Union[piece_types, str, int, None, bool]]] = {
            ("# Test", styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 1,
                data_types.REFERENCE: None
            },
            ("### Test Case here", styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 3,
                data_types.REFERENCE: None
            },
            ("###### Test Case here", styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 6,
                data_types.REFERENCE: None
            },
            ('### Test {#testLink}', styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 3,
                data_types.REFERENCE: "#testLink"
            },
            ('#### Test {#this_is_my_2_link}', styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 4,
                data_types.REFERENCE: "#this_is_my_2_link"
            },
            ('## Test {Test}', styling_types.GLOBAL, piece_types.TITLE): {
                data_types.TITLE_SIZE: 2,
                data_types.REFERENCE: None
            },
            ("[test link here](https://google.com)", styling_types.SPECIFIC, piece_types.HREF): {
                data_types.REFERENCE: "https://google.com"
            },
            ("- [x] Test", styling_types.GLOBAL, piece_types.BULLET): {
                data_types.CHECKED: True,
                data_types.HAS_TASK: True,
                data_types.DEEPNESS: 1
            },
            ("> - Test", styling_types.GLOBAL, piece_types.BULLET): {
                data_types.CHECKED: None,
                data_types.HAS_TASK: False,
                data_types.DEEPNESS: 1
            },
            ("- Test", styling_types.GLOBAL, piece_types.BULLET): {
                data_types.CHECKED: None,
                data_types.HAS_TASK: False,
                data_types.DEEPNESS: 1
            },
            ("  - Test", styling_types.GLOBAL, piece_types.BULLET): {
                data_types.CHECKED: None,
                data_types.HAS_TASK: False,
                data_types.DEEPNESS: 2
            },
            ("- [ ] Test", styling_types.GLOBAL, piece_types.BULLET): {
                data_types.CHECKED: False,
                data_types.HAS_TASK: True,
                data_types.DEEPNESS: 1
            }
        }

        for test, expected in test_cases.items():
            out = construct_line(line_content=test[0])
            to_test_styling = [styling_type for styling_type in out.styling[test[1]] if styling_type.style_type == test[2]][0]

            self.assertEqual(to_test_styling.style_type, test[2], "Styling type mismatch between output and expected")
            for data_type, data_value in expected.items():
                if data_value is None: self.assertIs(data_type not in to_test_styling.data.keys(), True, "Data value absense"); continue
                else: self.assertEqual(to_test_styling.data[data_type], expected[data_type], "Data mismatch between output and expected")

    def test_appending_style(self):
        """
        Tests if the parser appends specific and global styling types correctly into each 
        assined lists inside the line class
        """

        # Piece type, styling_type, start index, end_index
        appending_tests: list[Tuple[piece_types, styling_types, Tuple[int, int]]] = [
            (piece_types.BOLD, styling_types.SPECIFIC, (1, 4)),
            (piece_types.ITALIC, styling_types.SPECIFIC, (3,2)),
            (piece_types.TITLE, styling_types.GLOBAL, (2,4))
        ]

        for params in appending_tests:
            out = line()
            self.assertEqual(out.append_styling_piece(
                piece_type=params[0],
                index=params[2],
            ), True, "Operation of appending specific style on line failed")
            if params[1] is styling_types.GLOBAL: self.assertEqual(out.styling[styling_types.GLOBAL][0].style_type, params[0], "Styling not apppended to GLOBAL")
            elif params[1] is styling_types.SPECIFIC:
                styling_obj = out.styling[styling_types.SPECIFIC][0]
                self.assertEqual(styling_obj.style_type, params[0], "Styling not appended to SPECIFIC")
                self.assertEqual(styling_obj.index, params[2], "Styling sindex mismatch")

    def test_left_opened_styling(self):
        """
        Test that the program keeps a styling sequence in the content as long as
        it has not been closed yet
        """
        
        # input content, output content
        tests: list[Tuple[str, str]] = [
            ("This stying pattern (**) is nice", "This stying pattern (**) is nice"),
            ("I **love** this pattern *", "I love this pattern *"),
            ("~~ Check out those lines", "~~ Check out those lines")
        ]

        for test in tests: self.assertEqual(construct_line(test[0]).content, test[1])

    def test_removing_styling_sequences(self):
        """
        Test if the function for deleting/adding indexes from lines content
        is correctly updating the indexes of existing styling pieces
        """

        # Test text, indexes to be deleted (2 items a start and end value), potential styling indexes, expected change through deletion
        test_cases: dict[Tuple[str, Tuple[Tuple[int, int], Tuple[int,int]]], list[Tuple[Tuple[int,int], Tuple[int,int]]]] = {
            ("**Test*are*hot**yeaa", ((0,2), (15,17))): [((7,9), (5,7)), ((10,12), (8,10))],
            ("**I love tests**", ((0,2), (11,13))): [((3,11), (1,9))]
        }

        for test_params, expected in test_cases.items():
            out = line(test_params[0])
            for params in expected:
                out.styling[styling_types.SPECIFIC].append(piece(
                    style_type=piece_types.BOLD,
                    index=params[0]
                ))
            out.delete_indexes_from_content(
                test_params[1][0], 
                test_params[1][1]
            )

            for count, params in enumerate(expected):
                self.assertEqual(out.styling[styling_types.SPECIFIC][count].index, params[1])

    def test_index_offset(self):
        """
        Tests the capabilities of the parser to offset indexes
        correctly
        """

        test_cases: dict[tuple[tuple[int, int], tuple[int, int]], tuple[bool, tuple[int, int]]] = {
            ((6, 8), (3, 5)): (True, (4, 6)),
            ((6, 8), (3, 5)): (False, (8, 10)),
            ((2, 10), (3, 7)): (True, (2, 10)),
            ((2, 10), (3, 7)): (False, (2, 10)),
            ((6, 9), (2, 5)): (True, (3, 6)),
            ((6, 9), (2, 5)): (False, (9, 12)),
        }

        for (to_be_offset, index), (removal, expected) in test_cases.items():
            self.assertEqual(index_offset(to_be_offset=to_be_offset, indexes=[index], removal=removal), expected)

    def test_article_references(self):
        """
        Tests if the line constructor checks and logs made references
        and stops the user from adding non existant ones
        """

        # line content, references already defined, should be added
        test_cases: dict[str, Tuple[list[str], bool]] = {
            "[test](#test_case)": (["#test_case"], True),
            "[test](#test)": (["#test_case"], False),
            "[test](#this_is_a_test)": (["#this_is_a_test", "#test", "#ay"], True),
            "[test](#test)": (["#test_case", "#important", "#testing"], False),
        } 

        for line_content, params in test_cases.items():
            test_article = article()

            for reference_link in params[0]: test_article.reference_links[reference_link] = piece(style_type=piece_types.DUMMY)
            self.assertIs(params[1], len(construct_line(line_content, test_article).styling[styling_types.SPECIFIC]) != 0, f"({line_content})")

    def test_tree_search(self):
        """
        Tests if the tree_search function can find the correct line corresponding
        to the index in the article tree
        """
        test_cases: list[Tuple[tree_node, int, line, list[piece_types | None]]] = [
            (tree_node(
                styling_type=piece_types.BOLD, 
                child_lines={0: line(article_line=0)}), 
                0, line(article_line=0), [piece_types.BOLD]
            ),
            (tree_node(
                styling_type=piece_types.BOLD, 
                indexes=[0,1,2],
                child_nodes=[tree_node(styling_type=piece_types.BULLET, indexes=[2], child_lines={2: line(article_line=2)})],
                child_lines={0: line(article_line=0), 1: line(article_line=1)}),
                2, line(article_line=2), [piece_types.BOLD, piece_types.BULLET]
            ),
            (tree_node(
                styling_type=piece_types.BOLD, 
                indexes=[0,1,2],
                child_nodes=[tree_node(styling_type=piece_types.BULLET, indexes=[2], child_lines={2: line(article_line=2)})],
                child_lines={0: line(article_line=0), 1: line(article_line=1)}),
                1, line(article_line=1), [piece_types.BOLD]
            ),
        ]

        for (tree, to_find, expected_line, expected_path) in test_cases:
            with self.subTest(to_find_index=to_find, expected_path=expected_path):
                out = tree.search_in_tree(to_find_index=to_find)
                self.assertIsNotNone(out[0], "Expected line was not found in tree")
                if out[0] is None:
                    continue
                self.assertEqual(out[0].article_line, expected_line.article_line)
                self.assertEqual(out[1], expected_path, "Unexpected styling path returned")

    def test_get_child_node(self):
        """
        Tests if the correct tree node is returned when given a current line index
        """

        #! More tests
        # tree nodes to be used as article tree (origin), to be found (starting index), to search (index), to search (piece type)
        test_cases: list[tuple[tree_node, int, int, piece_types]] = [
            (tree_node(child_nodes=[tree_node(start_index=1, styling_type=piece_types.BLOCKQUOTE), tree_node(start_index=3, styling_type=piece_types.BULLET)]), 1, 2, piece_types.BLOCKQUOTE),
            (tree_node(child_nodes=[tree_node(start_index=4, end_index=8, styling_type=piece_types.BLOCKQUOTE), tree_node(start_index=3, styling_type=piece_types.BULLET)]), 3, 5, piece_types.BULLET),
        ]

        for test_case in test_cases:
            out = test_case[0].get_child_node(curr_line_count=test_case[2], styling_type=test_case[3])
            self.assertIsNot(out[1], None, "Tree node is expected to be found but func returned no valid node")
            self.assertIs(out[1].start_index if out[1] is not None else None, test_case[1], "Expected node output and real output mismatch (index)")
            self.assertIs(out[1].styling_type if out[1] is not None else None, test_case[3], "Expected node output and real output mismatch (styling_type)")

    def test_article_tree_structure(self):
        """
        Tests the programs capabilities to organise all individual lines
        in an tree format by grouping for multiline styles (found in handler config)
        """

        def search_line(path: tree_node, to_find: int, deepness: int = 0) -> tuple[bool, piece_types | None, int | None]:
            if path.child_lines.get(to_find): return (True, path.styling_type, deepness)
            if deepness == 0: deepness += 1
            for node in path.child_nodes:
                if to_find not in node.indexes: continue
                elif to_find in node.indexes and node.child_lines.get(to_find): return (True, node.styling_type, deepness)
                else: 
                    deepness += 1; child_search = search_line(path=node, to_find=to_find, deepness=deepness)
                    if child_search[0]: return child_search
                    else: continue

            return (False, None, None)

        # test file name (under tests/testdata), expected styling type in node, expected tree deepness
        test_cases: dict[str, list[tuple[piece_types | None, int]]] = {
            "article_tree_test1.md": [
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 3)
            ],
            "article_tree_test2.md": [
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 3),
                (piece_types.BLOCKQUOTE, 4),
                (piece_types.BLOCKQUOTE, 5),
                (piece_types.BLOCKQUOTE, 4),
                (piece_types.BLOCKQUOTE, 3),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 1),
            ],
            "article_tree_test3.md": [
                (None, 0),
                (None, 0),
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 3),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BLOCKQUOTE, 1),
                (None, 0),
                (piece_types.BULLET, 1),
                (piece_types.BULLET, 2),
                (piece_types.BULLET, 3),
                (piece_types.BULLET, 4),
                (piece_types.BULLET, 3),
                (piece_types.BULLET, 2),
                (None, 0)
            ],
            "article_tree_test4.md": [
                (None, 0),
                (piece_types.BULLET, 1),
                (piece_types.BULLET, 2),
                (piece_types.BULLET, 2),
                (piece_types.BLOCKQUOTE, 1),
                (piece_types.BLOCKQUOTE, 2),
                (piece_types.BULLET, 1),
                (piece_types.BULLET, 2),
                (piece_types.BULLET, 3),
                (piece_types.BLOCKQUOTE, 1)
            ]  
        }

        for file_path, line_locations in test_cases.items():
            parser_out = parse(markdown_article_path=f"./src/thebrainrot_blog/tests/testdata/{file_path}")
            self.assertNotEqual(parser_out, None, "Test file name not valid -> parser returned with none")
            if parser_out is None: continue
            for count, expected_location in enumerate(line_locations):
                search_out = search_line(path=parser_out.article_tree, to_find=count)
                self.assertNotEqual(search_out[0], False, "Line could not be found at expected loaction in tree structure")
                if not search_out[0]: continue

                self.assertEqual(expected_location[0], search_out[1], f"Line was found under unexpected node with styling type mismatch (was {search_out[1]}, should be {expected_location[0]})")
                self.assertEqual(expected_location[1], search_out[2], f"Line was found under unexpected tree deepness (was {search_out[2]}, should be {expected_location[1]} for {expected_location[0]})")