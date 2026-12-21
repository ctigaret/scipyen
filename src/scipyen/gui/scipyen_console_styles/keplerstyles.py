# SPDX-FileCopyrightText: 2024 Cezar C. Tigaret <cezar.tigaret@gmail.com>
# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-License-Identifier: GPL-3.0-or-later

r"""
See pygments.styles.default.py for syntax
"""
# WARNING: when creating a new style make sure the style's `name` attribute is
# identical to the class name (case-sensitive!)

from pygments.style import Style  # noqa: I001
from pygments.token import Keyword, Name, Comment, String, Error, \
     Number, Operator, Generic, Token, Whitespace

# from pygments import styles as pstyles

# from pygments.styles.native import NativeStyle

class KeplerDark(Style):
    name = "KeplerDark"

    background_color = '#232629'
    # highlight_color = '#404040'
    highlight_color = '#384f29'
    line_number_color = '#aaaaaa'

    styles = { # noqa: RUF012
        # Token:              '#d0d0d0',
        Token:              '#eeeeee',
        # Token:              '#ffff00',
        # Whitespace:         '#666666',
        Whitespace:         '#232629',

        Comment:            'italic #ababab',
        Comment.Preproc:    'noitalic bold #ff3a3a',
        # Comment.Special:    'noitalic bold #e50808 bg:#520000',
        Comment.Special:    'noitalic bold #e50808 bg:#920000',

        Keyword:            'bold #6ebf26',
        Keyword.Pseudo:     'nobold',
        Operator.Word:      'bold #6ebf26',

        String:             '#ed9d13',
        String.Other:       '#ffa500',

        Number:             '#51b2fd',

        Name.Builtin:       '#2fbccd',
        Name.Variable:      '#40ffff',
        Name.Constant:      '#40ffff',
        Name.Class:         'underline #71adff',
        Name.Function:      '#71adff',
        Name.Namespace:     'underline #71adff',
        Name.Exception:     '#bbbbbb',
        Name.Tag:           'bold #6ebf26',
        Name.Attribute:     '#bbbbbb',
        Name.Decorator:     '#ffa500',

        Generic.Heading:    'bold #ffffff',
        Generic.Subheading: 'underline #ffffff',
        Generic.Deleted:    '#ff3a3a',
        Generic.Inserted:   '#589819',
        # Generic.Error:      '#ff3a3a',
        Generic.Error:      '#ff6200',
        Generic.Emph:       'italic',
        Generic.Strong:     'bold',
        Generic.EmphStrong: 'bold italic',
        # Generic.Prompt:     '#aaaaaa',
        Generic.Prompt:     '#cccccc',
        # Generic.Output:     '#cccccc',
        Generic.Output:     '#eeeeee',
        # Generic.Traceback:  '#ff3a3a',
        Generic.Traceback:  '#ff6200',

        # Error:              'bg:#2d1e1e #a61717'
        Error:              'bg:#2d1e1e #a65e17'
        # Error:              'bg:#e3d2d2 #a61717'
        # Error:              '#a61717'
    }

class KeplerDark2(Style):
    name = "KeplerDark2"

    background_color = '#161718'
    # highlight_color = '#404040'
    highlight_color = '#384f29'
    line_number_color = '#aaaaaa'

    styles = { # noqa: RUF012
        # Token:              '#d0d0d0',
        Token:              '#eeeeee',
        # Token:              '#ffff00',
        # Whitespace:         '#666666',
        Whitespace:         '#232629',

        Comment:            'italic #ababab',
        Comment.Preproc:    'noitalic bold #ff3a3a',
        # Comment.Special:    'noitalic bold #e50808 bg:#520000',
        Comment.Special:    'noitalic bold #e50808 bg:#920000',

        Keyword:            'bold #6ebf26',
        Keyword.Pseudo:     'nobold',
        Operator.Word:      'bold #6ebf26',

        String:             '#ed9d13',
        String.Other:       '#ffa500',

        Number:             '#51b2fd',

        Name.Builtin:       '#2fbccd',
        Name.Variable:      '#40ffff',
        Name.Constant:      '#40ffff',
        Name.Class:         'underline #71adff',
        Name.Function:      '#71adff',
        Name.Namespace:     'underline #71adff',
        Name.Exception:     '#bbbbbb',
        Name.Tag:           'bold #6ebf26',
        Name.Attribute:     '#bbbbbb',
        Name.Decorator:     '#ffa500',

        Generic.Heading:    'bold #ffffff',
        Generic.Subheading: 'underline #ffffff',
        Generic.Deleted:    '#ff3a3a',
        Generic.Inserted:   '#589819',
        # Generic.Error:      '#ff3a3a',
        Generic.Error:      '#ff6200',
        Generic.Emph:       'italic',
        Generic.Strong:     'bold',
        Generic.EmphStrong: 'bold italic',
        # Generic.Prompt:     '#aaaaaa',
        Generic.Prompt:     '#cccccc',
        # Generic.Output:     '#cccccc',
        Generic.Output:     '#eeeeee',
        # Generic.Traceback:  '#ff3a3a',
        Generic.Traceback:  '#ff6200',

        # Error:              'bg:#2d1e1e #a61717'
        Error:              'bg:#2d1e1e #a65e17'
        # Error:              'bg:#e3d2d2 #a61717'
        # Error:              '#a61717'
    }

class KeplerLight(Style):
    name = "KeplerLight"

    # background_color = '#232629'
    background_color = "#ffffff"
    # highlight_color = '#404040'
    highlight_color = '#a5d883'
    line_number_color = '#aaaaaa'

    styles = { # noqa: RUF012
        # Token:              '#d0d0d0',
        Token:              '#232629',
        # Token:              '#ffff00',
        # Whitespace:         '#666666',
        # Whitespace:         '#232629',
        Whitespace:         "#ffffff",

        # Comment:            'italic #ababab',
        Comment:            'italic #64644b',
        Comment.Preproc:    'noitalic bold #a43340',
        # Comment.Preproc:    'noitalic bold #ff3a3a',
        # Comment.Special:    'noitalic bold #e50808 bg:#520000',
        Comment.Special:    'noitalic bold #e50808 bg:#920000',

        Keyword:            'bold #58961e',
        Keyword.Pseudo:     'nobold',
        Operator.Word:      'bold #58961e',

        String:             '#96610c',
        String.Other:       '#96644b',

        Number:             '#306a96',

        Name.Builtin:       '#228a96',
        Name.Variable:      '#289e9e',
        Name.Constant:      '#207e7e',
        Name.Class:         'underline #426796',
        Name.Function:      '#426796',
        Name.Namespace:     'underline #426796',
        # Name.Exception:     '#bbbbbb',
        Name.Exception:     '#960000',
        Name.Tag:           'bold #58961e',
        Name.Attribute:     '#737373',
        Name.Decorator:     '#646400',

        # Generic.Heading:    'bold #ffffff',
        Generic.Heading:    'bold #000000',
        Generic.Subheading: 'underline #000000',
        # Generic.Subheading: 'underline #ffffff',
        Generic.Deleted:    '#962222',
        Generic.Inserted:   '#579619',
        # Generic.Error:      '#ff3a3a',
        Generic.Error:      '#963a00',
        Generic.Emph:       'italic',
        Generic.Strong:     'bold',
        Generic.EmphStrong: 'bold italic',
        Generic.Prompt:     '#969696',
        # Generic.Prompt:     '#cccccc',
        Generic.Output:     '#646464',
        # Generic.Output:     '#eeeeee',
        # Generic.Traceback:  '#ff3a3a',
        Generic.Traceback:  '#963a00',

        # Error:              'bg:#2d1e1e #a61717',
        Error:              'bg:#2d1e1e #824812',
        # Error:              'bg:#e3d2d2 #a61717',
        # Error:              '#a61717',
    }

class Breeze(Style):
    name = "Breeze"

    # background_color = '#232629'
    background_color = "#ffffff"
    # highlight_color = '#404040'
    highlight_color = '#94caef'
    line_number_color = '#a0a0a0'

    styles = {  # noqa: RUF012
        # Token:              '#d0d0d0',
        Token:              '#161c1f',
        # Token:              '#ffff00',
        # Whitespace:         '#666666',
        # Whitespace:         '#232629',
        Whitespace:         "#ffffff",

        Comment:            '#898887',
        # Comment:            'italic #898887',
        Comment.Preproc:    '#607880',
        # Comment.Preproc:    'noitalic bold #607880',
        # Comment.Preproc:    'noitalic bold #ff3a3a',
        # Comment.Special:    'noitalic bold #e50808 bg:#520000',
        Comment.Special:    '#ca60ca',
        # Comment.Special:    'noitalic bold #e50808 bg:#920000',

        # Keyword:            'bold #58961e',
        Keyword:            'bold #1f1c1b',
        Keyword.Pseudo:     'nobold',
        Operator.Word:      '#ca60ca',

        String:             '#e31616',
        String.Other:       '#bf0303',

        Number:             '#306a96',

        Name.Builtin:       'bold #644a9b',
        Name.Variable:      '#289e9e',
        Name.Constant:      '#207e7e',
        Name.Class:         'underline #426796',
        Name.Function:      '#426796',
        Name.Namespace:     'underline #426796',
        # Name.Exception:     '#bbbbbb',
        Name.Exception:     '#960000',
        Name.Tag:           'bold #58961e',
        Name.Attribute:     '#737373',
        Name.Decorator:     '#646400',

        # Generic.Heading:    'bold #ffffff',
        Generic.Heading:    'bold #000000',
        Generic.Subheading: 'underline #000000',
        # Generic.Subheading: 'underline #ffffff',
        Generic.Deleted:    '#962222',
        Generic.Inserted:   '#579619',
        # Generic.Error:      '#ff3a3a',
        Generic.Error:      '#963a00',
        Generic.Emph:       'italic',
        Generic.Strong:     'bold',
        Generic.EmphStrong: 'bold italic',
        Generic.Prompt:     '#969696',
        # Generic.Prompt:     '#cccccc',
        Generic.Output:     '#646464',
        # Generic.Output:     '#eeeeee',
        # Generic.Traceback:  '#ff3a3a',
        Generic.Traceback:  '#963a00',

        # Error:              'bg:#2d1e1e #a61717',
        Error:              'bg:#2d1e1e #824812',
        # Error:              'bg:#e3d2d2 #a61717',
        # Error:              '#a61717',
    }

class KeplerLight2(Style):
    name = "KeplerLight2"

    # background_color = '#232629'
    background_color = "#ffffff"
    # highlight_color = '#404040'
    highlight_color = '#3daee9'
    line_number_color = '#aaaaaa'

    styles = {  # noqa: RUF012
        # Token:              '#d0d0d0',
        Token:              '#232629',
        # Token:              '#ffff00',
        # Whitespace:         '#666666',
        # Whitespace:         '#232629',
        Whitespace:         "#ffffff",

        # Comment:            'italic #ababab',
        Comment:            'italic #64644b',
        Comment.Preproc:    'noitalic bold #a43340',
        # Comment.Preproc:    'noitalic bold #ff3a3a',
        # Comment.Special:    'noitalic bold #e50808 bg:#520000',
        Comment.Special:    'noitalic bold #e50808 bg:#920000',

        Keyword:            'bold #58961e',
        Keyword.Pseudo:     'nobold',
        Operator.Word:      'bold #58961e',

        String:             '#96610c',
        String.Other:       '#96644b',

        Number:             '#306a96',

        Name.Builtin:       '#228a96',
        Name.Variable:      '#289e9e',
        Name.Constant:      '#207e7e',
        Name.Class:         'underline #426796',
        Name.Function:      '#426796',
        Name.Namespace:     'underline #426796',
        # Name.Exception:     '#bbbbbb',
        Name.Exception:     '#960000',
        Name.Tag:           'bold #58961e',
        Name.Attribute:     '#737373',
        Name.Decorator:     '#646400',

        # Generic.Heading:    'bold #ffffff',
        Generic.Heading:    'bold #000000',
        Generic.Subheading: 'underline #000000',
        # Generic.Subheading: 'underline #ffffff',
        Generic.Deleted:    '#962222',
        Generic.Inserted:   '#579619',
        # Generic.Error:      '#ff3a3a',
        Generic.Error:      '#963a00',
        Generic.Emph:       'italic',
        Generic.Strong:     'bold',
        Generic.EmphStrong: 'bold italic',
        Generic.Prompt:     '#969696',
        # Generic.Prompt:     '#cccccc',
        Generic.Output:     '#646464',
        # Generic.Output:     '#eeeeee',
        # Generic.Traceback:  '#ff3a3a',
        Generic.Traceback:  '#963a00',

        # Error:              'bg:#2d1e1e #a61717',
        Error:              'bg:#2d1e1e #824812',
        # Error:              'bg:#e3d2d2 #a61717',
        # Error:              '#a61717',
    }

# pstyles.STYLES[KeplerDark.name] = (KeplerDark.__module__, KeplerDark.__name__, ())
