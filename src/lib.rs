//! PyO3 bindings for the `louis` braille translator.
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use pyo3::create_exception;
use pyo3::exceptions::{
    PyBaseException, PyException, PyNotImplementedError, PyTypeError, PyValueError,
};
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::sync::PyOnceLock;
use pyo3::types::{PyDict, PyMapping, PyString, PyTuple};
use search_path::SearchPath;

create_exception!(
    louis_py,
    LouisError,
    PyException,
    "Base class for louis errors."
);
create_exception!(
    louis_py,
    TableParseError,
    LouisError,
    "Raised when a braille table fails to parse."
);
create_exception!(
    louis_py,
    TableCompileError,
    LouisError,
    "Raised when a rule of a braille table refers to something no rule defines."
);

/// Wrap a `louis::Error` into the appropriate Python exception.
/// Re-attaches to the interpreter so it can be used directly in `.map_err`.
fn to_pyerr(err: louis::Error) -> PyErr {
    Python::attach(|py| louis_exception(py, &err).unwrap_or_else(|failure| failure))
}

/// `err` as the appropriate Python exception.
fn louis_exception(py: Python<'_>, err: &louis::Error) -> PyResult<PyErr> {
    match err {
        louis::Error::Table(errors) => {
            let errors = errors
                .iter()
                .map(|error| table_error(py, error))
                .collect::<PyResult<Vec<_>>>()?;
            let exc = TableParseError::new_err(err.to_string());
            exc.value(py).setattr(intern!(py, "errors"), errors)?;
            Ok(exc)
        }
        louis::Error::Compile(compile) => {
            let exc = TableCompileError::new_err(err.to_string());
            let value = exc.value(py);
            value.setattr(intern!(py, "path"), compile.path())?;
            value.setattr(intern!(py, "line"), compile.line())?;
            set_compile_error_kind(value, compile.kind())?;
            Ok(exc)
        }
        _ => Ok(LouisError::new_err(err.to_string())),
    }
}

/// `error` as a `louis_py.TableError`.
fn table_error<'py>(py: Python<'py>, error: &louis::TableError) -> PyResult<Bound<'py, PyAny>> {
    use louis::TableError::*;
    let fields = PyDict::new(py);
    if let Syntax {
        path: Some(path), ..
    }
    | NotReadable { path, .. }
    | NotFound(path)
    | HyphenationNotFound(path)
    | HyphenationNotReadable { path, .. }
    | HyphenationSyntax { path, .. } = error
    {
        fields.set_item("path", path)?;
    }
    let kind = match error {
        Syntax { line, .. } => {
            fields.set_item("line", line)?;
            "SYNTAX"
        }
        IncludesNotSupportedInMemory => "INCLUDES_NOT_SUPPORTED_IN_MEMORY",
        NotReadable { .. } => "NOT_READABLE",
        NotFound(_) => "NOT_FOUND",
        HyphenationNotFound(_) => "HYPHENATION_NOT_FOUND",
        HyphenationNotReadable { .. } => "HYPHENATION_NOT_READABLE",
        HyphenationSyntax { .. } => "HYPHENATION_SYNTAX",
        CircularInclude(paths) => {
            fields.set_item("paths", PyTuple::new(py, paths)?)?;
            "CIRCULAR_INCLUDE"
        }
        IncludeTooDeep(depth) => {
            fields.set_item("depth", depth)?;
            "INCLUDE_TOO_DEEP"
        }
        ConflictingEndmodephrasePosition(emphasis_class) => {
            fields.set_item("emphasis_class", emphasis_class)?;
            "CONFLICTING_ENDMODEPHRASE_POSITION"
        }
        ConflictingEndcapsphrasePosition => "CONFLICTING_ENDCAPSPHRASE_POSITION",
        _ => return Err(unmapped(error)),
    };
    fields.set_item("kind", kind_member(py, "TableErrorKind", kind)?)?;
    fields.set_item("message", error.to_string())?;
    package(py)?.getattr("TableError")?.call((), Some(&fields))
}

/// Set `kind` and the attributes of `kind` on the `TableCompileError` `exc`.
fn set_compile_error_kind(
    exc: &Bound<'_, PyBaseException>,
    kind: &louis::CompileErrorKind,
) -> PyResult<()> {
    use louis::CompileErrorKind::*;
    let py = exc.py();
    for attribute in ["character", "base", "derived", "swap_class", "class_"] {
        exc.setattr(attribute, py.None())?;
    }
    let member = match kind {
        ImplicitCharacterNotDefined(character) => {
            exc.setattr("character", *character)?;
            "IMPLICIT_CHARACTER_NOT_DEFINED"
        }
        BaseCharacterNotDefined { base, derived } => {
            exc.setattr("base", *base)?;
            exc.setattr("derived", *derived)?;
            "BASE_CHARACTER_NOT_DEFINED"
        }
        SwapClassNotDefined(swap_class) => {
            exc.setattr("swap_class", swap_class)?;
            "SWAP_CLASS_NOT_DEFINED"
        }
        ClassNotDefined(class) => {
            exc.setattr("class_", class)?;
            "CLASS_NOT_DEFINED"
        }
        _ => return Err(unmapped(kind)),
    };
    exc.setattr("kind", kind_member(py, "CompileErrorKind", member)?)
}

/// The member `member` of the package's enum `kind`.
fn kind_member<'py>(py: Python<'py>, kind: &str, member: &str) -> PyResult<Bound<'py, PyAny>> {
    package(py)?.getattr(kind)?.getattr(member)
}

/// `NotImplementedError` for a louis-rs `error` that louis-py has no kind for.
fn unmapped(error: impl std::fmt::Display) -> PyErr {
    PyNotImplementedError::new_err(format!(
        "louis-py has no kind for this louis-rs error: {error}"
    ))
}

/// The package this module was loaded from.
static PACKAGE: OnceLock<String> = OnceLock::new();

/// The name of the package this module was loaded from.
fn package_name() -> &'static str {
    PACKAGE.get().expect("set when the module is initialized")
}

/// The package this module was loaded from, imported.
fn package(py: Python<'_>) -> PyResult<Bound<'_, PyModule>> {
    py.import(package_name())
}

/// Wrap a `louis::metadata::MetadataError` into the matching
/// `louis_py.metadata` exception.
fn to_metadata_pyerr(err: louis::metadata::MetadataError) -> PyErr {
    Python::attach(|py| metadata_exception(py, &err).unwrap_or_else(|failure| failure))
}

/// `err` as the matching `louis_py.metadata` exception.
fn metadata_exception(py: Python<'_>, err: &louis::metadata::MetadataError) -> PyResult<PyErr> {
    use louis::metadata::MetadataError::*;
    let class = match err {
        InvalidQuery(_) => "InvalidQueryError",
        Io(_) => "MetadataIOError",
        _ => "MetadataError",
    };
    let value = py
        .import(format!("{}.metadata", package_name()))?
        .getattr(class)?
        .call1((err.to_string(),))?;
    if let InvalidQuery(pair) = err {
        value.setattr(intern!(py, "pair"), pair)?;
    }
    Ok(PyErr::from_value(value))
}

/// Check that `obj` is a member of the enum `class` of the package this module was
/// loaded from, raising `TypeError` otherwise.
fn check_enum(obj: &Bound<'_, PyAny>, class: &str) -> PyResult<()> {
    let expected = package(obj.py())?.getattr(class)?;
    if obj.is_instance(&expected)? {
        Ok(())
    } else {
        Err(PyTypeError::new_err(format!(
            "expected {}.{class}, not {}",
            package_name(),
            obj.get_type().name()?
        )))
    }
}

/// The name of the enum member `member`.
fn member_name(member: &Bound<'_, PyAny>) -> PyResult<String> {
    member.getattr(intern!(member.py(), "name"))?.extract()
}

/// A `louis_py.Direction`, as the `louis::Direction` it names.
struct Direction(louis::Direction);

impl Direction {
    const FORWARD: Self = Self(louis::Direction::Forward);
}

impl<'a, 'py> FromPyObject<'a, 'py> for Direction {
    type Error = PyErr;

    fn extract(obj: Borrowed<'a, 'py, PyAny>) -> PyResult<Self> {
        check_enum(&obj, "Direction")?;
        match member_name(&obj)?.as_str() {
            "FORWARD" => Ok(Self(louis::Direction::Forward)),
            "BACKWARD" => Ok(Self(louis::Direction::Backward)),
            name => Err(PyValueError::new_err(format!(
                "louis_py.Direction.{name} has no louis-rs counterpart"
            ))),
        }
    }
}

/// A `louis_py.TranslationMode`, as the `louis::TranslationModes` its members
/// name.
#[derive(Default)]
struct Modes(louis::TranslationModes);

impl<'a, 'py> FromPyObject<'a, 'py> for Modes {
    type Error = PyErr;

    fn extract(obj: Borrowed<'a, 'py, PyAny>) -> PyResult<Self> {
        use louis::TranslationMode::*;
        check_enum(&obj, "TranslationMode")?;
        let mut modes = louis::TranslationModes::empty();
        for member in obj.try_iter()? {
            modes.insert(match member_name(&member?)?.as_str() {
                "NO_CONTRACTIONS" => NoContractions,
                "COMPBRL_AT_CURSOR" => CompbrlAtCursor,
                "COMPBRL_LEFT_CURSOR" => CompbrlLeftCursor,
                "NO_UNDEFINED" => NoUndefined,
                "PARTIAL_TRANS" => PartialTrans,
                name => {
                    return Err(PyValueError::new_err(format!(
                        "louis_py.TranslationMode.{name} has no louis-rs counterpart"
                    )));
                }
            });
        }
        Ok(Self(modes))
    }
}

/// The result of a translation. Mirrors `louis::TranslationResult`.
#[pyclass(frozen, get_all, module = "louis_py")]
pub struct TranslationResult {
    pub output: Py<PyString>,
    pub emphasis: Option<Py<PyTuple>>,
    pub output_positions: Py<PyTuple>,
    pub input_positions: Py<PyTuple>,
    pub cursor_position: Option<usize>,
}

#[pymethods]
impl TranslationResult {
    fn __repr__(&self, py: Python<'_>) -> PyResult<String> {
        Ok(format!(
            "TranslationResult(output={}, emphasis={}, output_positions={}, input_positions={}, cursor_position={})",
            self.output.bind(py).repr()?,
            (&self.emphasis).into_pyobject(py)?.repr()?,
            self.output_positions.bind(py).repr()?,
            self.input_positions.bind(py).repr()?,
            self.cursor_position.into_pyobject(py)?.repr()?,
        ))
    }

    fn __eq__(&self, py: Python<'_>, other: &Bound<'_, Self>) -> PyResult<bool> {
        self.fields(py)?.eq(other.get().fields(py)?)
    }

    fn __hash__(&self, py: Python<'_>) -> PyResult<isize> {
        self.fields(py)?.hash()
    }
}

impl TranslationResult {
    /// The fields as a tuple, in declaration order.
    fn fields<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyTuple>> {
        (
            &self.output,
            &self.emphasis,
            &self.output_positions,
            &self.input_positions,
            self.cursor_position,
        )
            .into_pyobject(py)
    }

    fn from_rust(py: Python<'_>, r: &louis::TranslationResult) -> PyResult<Self> {
        let emphasis = r
            .emphasis()
            .map(|emphasis| {
                PyTuple::new(
                    py,
                    emphasis
                        .spans()
                        .iter()
                        .map(|s| (s.class(), s.range().start, s.range().end)),
                )
            })
            .transpose()?;
        Ok(Self {
            output: PyString::new(py, r.output()).unbind(),
            emphasis: emphasis.map(Bound::unbind),
            output_positions: PyTuple::new(py, r.output_positions())?.unbind(),
            input_positions: PyTuple::new(py, r.input_positions())?.unbind(),
            cursor_position: r.cursor_position(),
        })
    }
}

/// A Python object with a `table` method, as a `louis::TableProvider`.
struct Provider {
    inner: Py<PyAny>,
    /// The first exception `table` raised.
    error: OnceLock<PyErr>,
}

impl Provider {
    fn new(inner: Py<PyAny>) -> Self {
        Self {
            inner,
            error: OnceLock::new(),
        }
    }

    /// Call `load` without the GIL. If the provider raised an exception, return
    /// that instead of the result.
    fn load<T: Send>(
        self,
        py: Python<'_>,
        load: impl FnOnce(&Self) -> Result<T, louis::Error> + Send,
    ) -> PyResult<T> {
        let result = py.detach(|| load(&self));
        match self.error.into_inner() {
            Some(err) => Err(err),
            None => result.map_err(to_pyerr),
        }
    }
}

impl louis::TableProvider for Provider {
    fn table(&self, name: &str) -> Option<String> {
        if self.error.get().is_some() {
            return None;
        }
        Python::attach(|py| {
            self.inner
                .bind(py)
                .call_method1(intern!(py, "table"), (name,))?
                .extract()
        })
        .unwrap_or_else(|err| {
            let _ = self.error.set(err);
            None
        })
    }
}

/// Where tables come from.
enum Source {
    SearchPath(Vec<PathBuf>),
    Provider(Provider),
}

impl Source {
    /// `search_path` or `provider` when given, otherwise the default.
    fn new(
        py: Python<'_>,
        search_path: Option<Vec<PathBuf>>,
        provider: Option<Py<PyAny>>,
    ) -> PyResult<Self> {
        match (search_path, provider) {
            (Some(_), Some(_)) => Err(PyValueError::new_err(
                "cannot specify both search_path and provider",
            )),
            (Some(search_path), None) => Ok(Self::SearchPath(search_path)),
            (None, Some(provider)) => Ok(Self::Provider(Provider::new(provider))),
            (None, None) => Self::default(py),
        }
    }

    /// The directories in `LOUIS_TABLE_PATH`. When that is unset, louis-tables
    /// if it is installed, otherwise the current directory.
    fn default(py: Python<'_>) -> PyResult<Self> {
        if let Ok(table_path) = SearchPath::new("LOUIS_TABLE_PATH") {
            return Ok(Self::SearchPath(table_path.into()));
        }
        let louis_tables = package(py)?.getattr("_louis_tables")?.call0()?;
        Ok(if louis_tables.is_none() {
            Self::SearchPath(vec![PathBuf::from(".")])
        } else {
            Self::Provider(Provider::new(louis_tables.unbind()))
        })
    }

    /// Call the function for this kind of source, without the GIL.
    fn load<T: Send>(
        self,
        py: Python<'_>,
        with_search_path: impl FnOnce(Vec<PathBuf>) -> Result<T, louis::Error> + Send,
        with_provider: impl FnOnce(&Provider) -> Result<T, louis::Error> + Send,
    ) -> PyResult<T> {
        match self {
            Self::SearchPath(search_path) => py
                .detach(|| with_search_path(search_path))
                .map_err(to_pyerr),
            Self::Provider(provider) => provider.load(py, with_provider),
        }
    }
}

/// Which characters stand for the braille cells, such as ASCII braille,
/// loaded from a liblouis display table (`.dis`). Immutable and safe to share
/// across threads; one encoding can serve translators in both directions.
#[pyclass(frozen, module = "louis_py")]
pub struct BrailleEncoding {
    inner: louis::BrailleEncoding,
    encoder: PyOnceLock<Py<Encoder>>,
}

#[pymethods]
impl BrailleEncoding {
    /// Load the display table `table`, looking it and every `include` up in
    /// `search_path` when given, otherwise in `LOUIS_TABLE_PATH`, as
    /// `Translator` does. With `provider`, their text comes from its `table`
    /// method instead.
    #[new]
    #[pyo3(signature = (table, *, search_path = None, provider = None))]
    fn new(
        py: Python<'_>,
        table: PathBuf,
        search_path: Option<Vec<PathBuf>>,
        provider: Option<Py<PyAny>>,
    ) -> PyResult<Self> {
        let inner = Source::new(py, search_path, provider)?.load(
            py,
            |search_path| louis::BrailleEncoding::with_search_path(&table, search_path),
            |provider| louis::BrailleEncoding::with_provider(&table, provider),
        )?;
        Ok(Self {
            inner,
            encoder: PyOnceLock::new(),
        })
    }

    /// Build an encoding from raw display table source text. Does not resolve
    /// `include` directives.
    #[staticmethod]
    fn from_table_source(py: Python<'_>, table: &str) -> PyResult<Self> {
        let inner = py
            .detach(|| louis::BrailleEncoding::from_table_source(table))
            .map_err(to_pyerr)?;
        Ok(Self {
            inner,
            encoder: PyOnceLock::new(),
        })
    }

    /// The encoding compiled for writing braille, to `Encoder.encode`
    /// Unicode braille with. Built on first access.
    #[getter]
    fn encoder(&self, py: Python<'_>) -> PyResult<Py<Encoder>> {
        self.encoder
            .get_or_try_init(py, || {
                Py::new(
                    py,
                    Encoder {
                        inner: self.inner.encoder(),
                    },
                )
            })
            .map(|encoder| encoder.clone_ref(py))
    }
}

/// A `BrailleEncoding` compiled for writing braille, from
/// `BrailleEncoding.encoder`. Immutable and safe to share across threads.
#[pyclass(frozen, module = "louis_py")]
pub struct Encoder {
    inner: louis::Encoder,
}

#[pymethods]
impl Encoder {
    /// `braille`, Unicode braille, in this encoding. A cell without a
    /// `display` rule, and any other character, stays as it is.
    fn encode(&self, py: Python<'_>, braille: &str) -> String {
        py.detach(|| self.inner.encode(braille))
    }
}

/// `translator`, reading and writing braille in `encoding` when one is given.
fn encoded(
    translator: louis::Translator,
    encoding: Option<&louis::BrailleEncoding>,
) -> louis::Translator {
    match encoding {
        Some(encoding) => translator.with_braille_encoding(encoding),
        None => translator,
    }
}

/// A compiled braille translator. Immutable and safe to share across threads.
#[pyclass(frozen, module = "louis_py")]
pub struct Translator {
    inner: louis::Translator,
}

#[pymethods]
impl Translator {
    /// Compile `tables`, looking each name and every `include` up in
    /// `search_path` when given, otherwise in `LOUIS_TABLE_PATH` (split on the
    /// platform separator). When that is unset, louis-tables is the provider
    /// if it is installed, otherwise it looks in `.`. Names are joined onto
    /// each entry in order and the first existing file wins; nothing is added
    /// to the list, so a table's own directory is searched only when listed
    /// and an absolute table name resolves against any non-empty search path.
    /// With `provider`, the text of the tables and every `include` comes from
    /// its `table` method instead.
    /// Braille is read and written in `braille_encoding` when given, otherwise
    /// as Unicode braille.
    #[new]
    #[pyo3(signature = (
        tables,
        direction = Direction::FORWARD,
        *,
        search_path = None,
        provider = None,
        braille_encoding = None,
    ))]
    fn new(
        py: Python<'_>,
        tables: Vec<PathBuf>,
        direction: Direction,
        search_path: Option<Vec<PathBuf>>,
        provider: Option<Py<PyAny>>,
        braille_encoding: Option<Bound<'_, BrailleEncoding>>,
    ) -> PyResult<Self> {
        let Direction(dir) = direction;
        let encoding = braille_encoding.as_ref().map(|e| &e.get().inner);
        let inner = Source::new(py, search_path, provider)?.load(
            py,
            |search_path| {
                louis::Translator::with_search_path(&tables, dir, search_path)
                    .map(|translator| encoded(translator, encoding))
            },
            |provider| {
                louis::Translator::with_provider(&tables, dir, provider)
                    .map(|translator| encoded(translator, encoding))
            },
        )?;
        Ok(Self { inner })
    }

    /// Build a translator from raw table source text. Does not resolve
    /// `include` directives.
    #[staticmethod]
    #[pyo3(signature = (table, direction = Direction::FORWARD, *, braille_encoding = None))]
    fn from_table_source(
        py: Python<'_>,
        table: &str,
        direction: Direction,
        braille_encoding: Option<Bound<'_, BrailleEncoding>>,
    ) -> PyResult<Self> {
        let Direction(dir) = direction;
        let encoding = braille_encoding.as_ref().map(|e| &e.get().inner);
        let inner = py
            .detach(|| {
                louis::Translator::from_table_source(table, dir)
                    .map(|translator| encoded(translator, encoding))
            })
            .map_err(to_pyerr)?;
        Ok(Self { inner })
    }

    /// The class names emphasis spans can use: those the tables declare with
    /// `emphclass`, such as `italic` or `bold`, in the order they declare
    /// them, then `EmphasisSpan.COMPUTER_BRAILLE`, which needs no declaration.
    #[getter]
    fn emphasis_classes(&self) -> Vec<String> {
        self.inner
            .emphasis_classes()
            .map(ToOwned::to_owned)
            .collect()
    }

    /// Translate `text`.
    fn translate(&self, py: Python<'_>, text: &str) -> String {
        py.detach(|| self.inner.translate(text))
    }

    /// Translate `text` with options, and report which input became which output.
    #[pyo3(signature = (text, *, mode = Modes::default(), emphasis = None, cursor_position = None))]
    fn translate_with_options(
        &self,
        py: Python<'_>,
        text: &str,
        mode: Modes,
        emphasis: Option<Vec<(String, usize, usize)>>,
        cursor_position: Option<usize>,
    ) -> PyResult<TranslationResult> {
        let mut options = louis::TranslationOptions::default().with_modes(mode.0);
        if let Some(spans) = emphasis {
            let emphasis: louis::Emphasis = spans
                .into_iter()
                .map(|(class, start, end)| louis::EmphasisSpan::new(class, start..end))
                .collect();
            options = options.with_emphasis(emphasis);
        }
        if let Some(position) = cursor_position {
            options = options.with_cursor_position(position);
        }
        let result = py.detach(|| self.inner.translate_with_options(text, &options));
        TranslationResult::from_rust(py, &result)
    }
}

/// `pairs`, a mapping of keys to values or an iterable of `(key, value)`
/// tuples, as a `louis::metadata::Query`.
fn query_from_pairs(pairs: &Bound<'_, PyAny>) -> PyResult<louis::metadata::Query> {
    let pairs = match pairs.cast::<PyMapping>() {
        Ok(mapping) => mapping.items()?.into_any(),
        Err(_) => pairs.clone(),
    };
    pairs
        .try_iter()?
        .map(|pair| pair?.extract::<(String, String)>())
        .collect()
}

/// A query into the metadata of tables: `key:value` pairs that a table must
/// all carry to match.
#[pyclass(frozen, eq, module = "louis_py.metadata")]
#[derive(PartialEq)]
pub struct Query {
    inner: louis::metadata::Query,
}

#[pymethods]
impl Query {
    /// Build a query from a mapping of keys to values or from `(key, value)`
    /// pairs.
    #[new]
    fn new(pairs: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            inner: query_from_pairs(pairs)?,
        })
    }

    /// Parse a query: `key:value` pairs separated by whitespace, such as
    /// `language:de grade:2`.
    #[staticmethod]
    fn parse(text: &str) -> PyResult<Self> {
        let inner = text.parse().map_err(to_metadata_pyerr)?;
        Ok(Self { inner })
    }

    fn __str__(&self) -> String {
        self.inner.to_string()
    }
}

/// A query given as a `Query`, a string to parse, a mapping of keys to values
/// or `(key, value)` pairs.
#[derive(FromPyObject)]
enum AnyQuery<'py> {
    Query(Bound<'py, Query>),
    Text(String),
    Pairs(Bound<'py, PyAny>),
}

impl AnyQuery<'_> {
    fn into_query(self) -> PyResult<louis::metadata::Query> {
        match self {
            Self::Query(query) => Ok(query.get().inner.clone()),
            Self::Text(text) => text.parse().map_err(to_metadata_pyerr),
            Self::Pairs(pairs) => query_from_pairs(&pairs),
        }
    }
}

/// The metadata of a table, the `#+key: value` and `#-key: value` lines in its
/// header.
#[pyclass(frozen, module = "louis_py.metadata")]
pub struct Table {
    inner: louis::metadata::Table,
}

#[pymethods]
impl Table {
    /// Read the metadata of `table`, looking it up as `Translator` does. The
    /// tables it includes are not read.
    #[new]
    #[pyo3(signature = (table, *, search_path = None, provider = None))]
    fn new(
        py: Python<'_>,
        table: PathBuf,
        search_path: Option<Vec<PathBuf>>,
        provider: Option<Py<PyAny>>,
    ) -> PyResult<Self> {
        let inner = Source::new(py, search_path, provider)?.load(
            py,
            |search_path| louis::metadata::Table::with_search_path(&table, search_path),
            |provider| louis::metadata::Table::with_provider(&table, provider),
        )?;
        Ok(Self { inner })
    }

    /// The path to load the table by.
    #[getter]
    fn path(&self) -> &Path {
        self.inner.path()
    }

    /// The values the table has for `key`, in the order of the file.
    fn values(&self, key: &str) -> Vec<&str> {
        self.inner.values(key).collect()
    }

    /// Whether `Index.find` would find the table by `query`.
    fn matches(&self, query: AnyQuery<'_>) -> PyResult<bool> {
        Ok(self.inner.matches(&query.into_query()?))
    }
}

/// The metadata of a set of tables, such as those on a search path, to find
/// tables by.
#[pyclass(frozen, module = "louis_py.metadata")]
pub struct Index {
    inner: louis::metadata::Index,
}

#[pymethods]
impl Index {
    /// Index the tables in `search_path` when given, otherwise those
    /// `Translator` uses by default.
    #[new]
    #[pyo3(signature = (*, search_path = None))]
    fn new(py: Python<'_>, search_path: Option<Vec<PathBuf>>) -> PyResult<Self> {
        let inner = match Source::new(py, search_path, None)? {
            Source::SearchPath(search_path) => py
                .detach(|| louis::metadata::Index::with_search_path(search_path))
                .map_err(to_metadata_pyerr)?,
            Source::Provider(provider) => {
                let names: Vec<String> = provider
                    .inner
                    .bind(py)
                    .call_method0(intern!(py, "names"))?
                    .extract()?;
                provider.load(py, |provider| {
                    names
                        .iter()
                        .map(|name| louis::metadata::Table::with_provider(name, provider))
                        .collect()
                })?
            }
        };
        Ok(Self { inner })
    }

    /// Index `tables`, an iterable of `Table`. Tables without a `#+key: value`
    /// line are left out.
    #[staticmethod]
    fn from_tables(tables: &Bound<'_, PyAny>) -> PyResult<Self> {
        let inner = tables
            .try_iter()?
            .map(|table| Ok(table?.cast::<Table>()?.get().inner.clone()))
            .collect::<PyResult<_>>()?;
        Ok(Self { inner })
    }

    /// The tables in the index, in no particular order.
    #[getter]
    fn tables(&self) -> Vec<Table> {
        self.inner
            .tables()
            .map(|table| Table {
                inner: table.clone(),
            })
            .collect()
    }

    /// The tables that match `query`, best match first.
    fn find(&self, query: AnyQuery<'_>) -> PyResult<Vec<&Path>> {
        Ok(self.inner.find(&query.into_query()?))
    }
}

/// The `_louis_py` extension module. Public API lives in the `louis_py`
/// Python package, which re-exports from here.
#[pymodule]
fn _louis_py(m: &Bound<'_, PyModule>) -> PyResult<()> {
    let py = m.py();
    let name = m.name()?;
    let name = name.to_cow()?;
    let package = name
        .rsplit_once('.')
        .map_or("louis_py", |(package, _)| package);
    let _ = PACKAGE.set(package.to_owned());
    let _ = pyo3_log::Logger::new(py, pyo3_log::Caching::Nothing)?.install();
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add("LOUIS_RS_VERSION", louis::VERSION)?;
    let types = [
        py.get_type::<BrailleEncoding>(),
        py.get_type::<Encoder>(),
        py.get_type::<Translator>(),
        py.get_type::<TranslationResult>(),
        py.get_type::<LouisError>(),
        py.get_type::<TableParseError>(),
        py.get_type::<TableCompileError>(),
    ];
    for class in types {
        class.setattr(intern!(py, "__module__"), package)?;
        m.add(class.name()?, class)?;
    }
    let metadata = format!("{package}.metadata");
    for class in [
        py.get_type::<Index>(),
        py.get_type::<Query>(),
        py.get_type::<Table>(),
    ] {
        class.setattr(intern!(py, "__module__"), &metadata)?;
        m.add(class.name()?, class)?;
    }
    Ok(())
}
