%% mhsphd.cls -- style file for the doctoral thesis
%% "Detect, Locate, or Defer: Risk-Controlled Multimodal Perception for
%%  Underwater Structural Inspection"
%%
%% Decisions taken in this file (see Research Plan, Ch. 8):
%%   * report base, 11pt, A4
%%   * two-sided by default, for binding; build with [oneside] for review copies
%%   * margins 3.0cm inner / 2.2cm outer, 2.6cm top, 2.8cm bottom
%%   * Latin Modern text and maths, 1.5 line spacing
%%   * navy/teal accent palette shared with the doctoral seminar
%%   * natbib + plainnat; no bibtex backend beyond plain
%%   * theorem/definition environments for the decision-theoretic chapters
%%   * listings tuned for Python
%%   * options: [oneside] [draft] [linenumbers] [12pt]
%%
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{mhsphd}[2026/12/19 v1.0 Doctoral thesis class]

\newif\ifmhs@draft \mhs@draftfalse
\newif\ifmhs@lineno \mhs@linenofalse

\DeclareOption{draft}{\mhs@drafttrue\PassOptionsToClass{draft}{report}}
\DeclareOption{linenumbers}{\mhs@linenotrue}
\DeclareOption{oneside}{\PassOptionsToClass{oneside}{report}}
\DeclareOption{twoside}{\PassOptionsToClass{twoside}{report}}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{report}}
\ExecuteOptions{twoside}
\ProcessOptions\relax

\LoadClass[11pt,a4paper]{report}

% ---------------------------------------------------------------- fonts, page
\RequirePackage[T1]{fontenc}
\RequirePackage[utf8]{inputenc}
\RequirePackage{lmodern}
\RequirePackage{textcomp}

\RequirePackage{geometry}
\if@twoside
  \geometry{a4paper,inner=3.0cm,outer=2.2cm,top=2.6cm,bottom=2.8cm,
            headheight=15pt,headsep=0.7cm,footskip=1.1cm}
\else
  \geometry{a4paper,left=2.6cm,right=2.6cm,top=2.6cm,bottom=2.8cm,
            headheight=15pt,headsep=0.7cm,footskip=1.1cm}
\fi

\RequirePackage{setspace}
\onehalfspacing
\setlength{\emergencystretch}{1.5em}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.45em}
\raggedbottom

% ------------------------------------------------------------ maths, graphics
\RequirePackage{amsmath}
\RequirePackage{amssymb}
\RequirePackage{amsthm}
\RequirePackage{bm}
\RequirePackage{graphicx}
\RequirePackage{tikz}
\usetikzlibrary{arrows.meta,positioning,shapes.geometric,shapes.misc,fit,backgrounds,calc,patterns}
\RequirePackage{booktabs}
\RequirePackage{tabularx}
\RequirePackage{array}
\RequirePackage{longtable}
\RequirePackage{float}
\RequirePackage{enumitem}
\setlist[itemize]{nosep,leftmargin=1.4em}
\setlist[enumerate]{nosep,leftmargin=1.6em}
\RequirePackage{caption}
\captionsetup{font=small,labelfont=bf,labelsep=period,
              justification=raggedright,singlelinecheck=false,margin=0.5cm}
\renewcommand{\arraystretch}{1.14}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\newcolumntype{Y}{>{\raggedright\arraybackslash}X}
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}

% --------------------------------------------------------------------- colour
\RequirePackage{xcolor}
\definecolor{navy}{HTML}{17365D}
\definecolor{teal}{HTML}{1F6F78}
\definecolor{sand}{HTML}{EFE7D8}
\definecolor{mist}{HTML}{EDF2F5}
\definecolor{muted}{HTML}{5B6770}
\definecolor{alarm}{HTML}{9B2226}

% ------------------------------------------------------------- section layout
\RequirePackage{titlesec}
\titleformat{\chapter}[display]
  {\normalfont\Large\bfseries\color{navy}}
  {\filleft\MakeUppercase{\chaptertitlename}\ \thechapter}
  {14pt}
  {\titlerule[0.8pt]\vspace{10pt}\Huge\raggedright}
\titlespacing*{\chapter}{0pt}{-18pt}{26pt}
\titleformat{\section}
  {\normalfont\large\bfseries\color{navy}}{\thesection}{0.8em}{}
\titleformat{\subsection}
  {\normalfont\normalsize\bfseries\color{teal}}{\thesubsection}{0.7em}{}
\titleformat{\paragraph}[runin]
  {\normalfont\normalsize\bfseries\color{navy}}{}{0pt}{}[.]
\titlespacing*{\paragraph}{0pt}{0.9em}{0.6em}
\setcounter{secnumdepth}{3}
\setcounter{tocdepth}{1}

% ------------------------------------------------------------------- headers
\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\if@twoside
  \fancyhead[LE]{\small\itshape\color{muted}\thepage}
  \fancyhead[RO]{\small\itshape\color{muted}\thepage}
  \fancyhead[RE]{\small\itshape\color{muted}\leftmark}
  \fancyhead[LO]{\small\itshape\color{muted}\rightmark}
\else
  \fancyhead[L]{\small\itshape\color{muted}\leftmark}
  \fancyhead[R]{\small\itshape\color{muted}\thepage}
\fi
\renewcommand{\headrulewidth}{0.3pt}
\renewcommand{\headrule}{\hbox to\headwidth{\color{muted!50}\leaders\hrule height \headrulewidth\hfill}}
\fancypagestyle{plain}{%
  \fancyhf{}%
  \fancyhead[R]{\small\thepage}%
  \renewcommand{\headrulewidth}{0pt}%
}

% --------------------------------------------------------------- theorem kit
\theoremstyle{plain}
\newtheorem{theorem}{Theorem}[chapter]
\newtheorem{proposition}[theorem]{Proposition}
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{corollary}[theorem]{Corollary}
\theoremstyle{definition}
\newtheorem{definition}[theorem]{Definition}
\newtheorem{assumption}[theorem]{Assumption}
\newtheorem{example}[theorem]{Example}
\theoremstyle{remark}
\newtheorem{remark}[theorem]{Remark}

% ------------------------------------------------------------------- listings
\RequirePackage{listings}
\lstdefinestyle{python}{
  language=Python,
  basicstyle=\ttfamily\footnotesize,
  keywordstyle=\color{navy}\bfseries,
  commentstyle=\color{muted}\itshape,
  stringstyle=\color{teal},
  numbers=left, numberstyle=\tiny\color{muted}, numbersep=6pt,
  frame=single, rulecolor=\color{muted!40},
  backgroundcolor=\color{mist},
  showstringspaces=false, breaklines=true, breakatwhitespace=true,
  tabsize=4, captionpos=b, upquote=true,
}
\lstset{style=python}
\lstnewenvironment{code}[1][]{\lstset{#1}}{}

% -------------------------------------------------------- bibliography, links
\RequirePackage[numbers,sort&compress]{natbib}
\bibliographystyle{plainnat}
\RequirePackage[hidelinks]{hyperref}
\hypersetup{
  colorlinks=true,
  linkcolor=navy, citecolor=navy, urlcolor=teal,
  pdftitle={Detect, Locate, or Defer: Risk-Controlled Multimodal Perception for Underwater Structural Inspection},
  pdfauthor={MHS},
  pdfsubject={Doctoral thesis},
  pdfkeywords={underwater inspection, multimodal imagery, sonar, damage detection, conformal risk control, uncertainty quantification}
}
\RequirePackage{cleveref}
\crefname{figure}{Figure}{Figures}
\crefname{table}{Table}{Tables}
\crefname{chapter}{Chapter}{Chapters}
\crefname{section}{Section}{Sections}
\crefname{equation}{Equation}{Equations}
\crefname{theorem}{Theorem}{Theorems}
\crefname{definition}{Definition}{Definitions}

% ------------------------------------------------------- draft watermark, line
\ifmhs@draft
  \AddToHook{shipout/background}{%
    \begin{tikzpicture}[remember picture,overlay]
      \node[rotate=45,font=\Huge\bfseries,text=alarm!18]
        at (current page.center) {DRAFT};
    \end{tikzpicture}}
\fi
\ifmhs@lineno
  \RequirePackage{lineno}
  \linenumbers
\fi

% ------------------------------------------------------------- short commands
\RequirePackage{xspace}
\newcommand{\ie}{\textit{i.e.}\xspace}
\newcommand{\eg}{\textit{e.g.}\xspace}
\newcommand{\etal}{\textit{et al.}\xspace}
\newcommand{\cf}{\textit{cf.}\xspace}
\newcommand{\term}[1]{\textit{#1}}
\newcommand{\acr}[1]{\textsc{#1}}
\newcommand{\keypoint}[1]{%
  \begin{quote}\small\itshape\color{navy}#1\end{quote}}
\newcommand{\R}{\mathbb{R}}
\newcommand{\E}{\mathbb{E}}
\newcommand{\Prob}{\mathbb{P}}
\newcommand{\indic}[1]{\mathbf{1}\{#1\}}
\newcommand{\mIoU}{\mathrm{mIoU}}
\newcommand{\opt}{o}
\newcommand{\son}{s}
\newcommand{\xopt}{\bm{x}^{\opt}}
\newcommand{\xson}{\bm{x}^{\son}}
\newcommand{\ours}{this thesis}
\newcommand{\defer}{\textsc{defer}}

% ---------------------------------------------------------------- title data
\newcommand{\mhs@title}{}
\newcommand{\mhs@subtitle}{}
\newcommand{\mhs@author}{}
\newcommand{\mhs@degree}{Doctor of Philosophy}
\newcommand{\mhs@dept}{Department of \ldots}
\newcommand{\mhs@inst}{University of \ldots}
\newcommand{\mhs@supervisor}{}
\newcommand{\mhs@date}{December 2026}
\newcommand{\thesistitle}[1]{\renewcommand{\mhs@title}{#1}}
\newcommand{\thesissubtitle}[1]{\renewcommand{\mhs@subtitle}{#1}}
\newcommand{\thesisauthor}[1]{\renewcommand{\mhs@author}{#1}}
\newcommand{\thesisdegree}[1]{\renewcommand{\mhs@degree}{#1}}
\newcommand{\thesisdept}[1]{\renewcommand{\mhs@dept}{#1}}
\newcommand{\thesisinst}[1]{\renewcommand{\mhs@inst}{#1}}
\newcommand{\thesissupervisor}[1]{\renewcommand{\mhs@supervisor}{#1}}
\newcommand{\thesisdate}[1]{\renewcommand{\mhs@date}{#1}}
\newcommand{\printtitle}{\mhs@title}
\newcommand{\printsubtitle}{\mhs@subtitle}
\newcommand{\printauthor}{\mhs@author}
\newcommand{\printdate}{\mhs@date}

\newcommand{\maketitlepage}{%
\begin{titlepage}
\begin{tikzpicture}[remember picture,overlay]
  \fill[navy] (current page.north west) rectangle ([yshift=-3.2cm]current page.north east);
  \fill[teal] ([yshift=-3.2cm]current page.north west) rectangle ([yshift=-3.36cm]current page.north east);
  \node[anchor=west,text=white,font=\Large\scshape]
    at ([xshift=2.5cm,yshift=-1.6cm]current page.north west) {\mhs@inst};
  \node[anchor=east,text=white,font=\small]
    at ([xshift=-2.5cm,yshift=-1.6cm]current page.north east) {\mhs@dept};
\end{tikzpicture}%
\vspace*{4.4cm}
\begin{flushleft}
{\color{navy}\Huge\bfseries \mhs@title}\\[0.7cm]
{\color{muted}\large\itshape \mhs@subtitle}
\end{flushleft}
\vfill
\begin{flushleft}
{\large \mhs@author}\\[0.35cm]
{\small A dissertation submitted for the degree of \mhs@degree}\\[0.9cm]
{\small Supervisor: \mhs@supervisor}\\[0.15cm]
{\small \mhs@date}
\end{flushleft}
\end{titlepage}%
}

\endinput
