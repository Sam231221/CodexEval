# Selected Quick Tasks Problem Statements

## django\_\_django-11119 (django/django)

Engine.render_to_string() should honor the autoescape attribute
Description
In Engine.render_to_string, a Context is created without specifying the engine autoescape attribute. So if you create en engine with autoescape=False and then call its render_to_string() method, the result will always be autoescaped. It was probably overlooked in [19a5f6da329d58653bcda85].

---

## psf\_\_requests-1921 (psf/requests)

Removing a default header of a session
[The docs](http://docs.python-requests.org/en/latest/user/advanced/#session-objects) say that you can prevent sending a session header by setting the headers value to None in the method's arguments. You would expect (as [discussed on IRC](https://botbot.me/freenode/python-requests/msg/10788170/)) that this would work for session's default headers, too:

```python
session = requests.Session()
# Do not send Accept-Encoding
session.headers['Accept-Encoding'] = None
```

What happens is that "None" gets sent as the value of header.

```
Accept-Encoding: None
```

For the reference, here is a way that works:

```python
del session.headers['Accept-Encoding']
```

---

## pytest-dev\_\_pytest-7982 (pytest-dev/pytest)

Symlinked directories not collected since pytest 6.1.0
When there is a symlink to a directory in a test directory, is is just skipped over, but it should be followed and collected as usual.

This regressed in b473e515bc57ff1133fe650f1e7e6d7e22e5d841 (included in 6.1.0). For some reason I added a `follow_symlinks=False` in there, I don't remember why, but it does not match the previous behavior and should be removed.

PR for this is coming up.

python -m swebench.harness.run_evaluation \
 --dataset_name SWE-bench/SWE-bench_Verified \
 --predictions_path "$ROOT/predictions/SWE-02_run-01.jsonl" \
 --max_workers 1 \
 --instance_ids psf\_\_requests-1921 \
 --run_id SWE-02-run-01-evalretry1 \
 --namespace ''

---

## matplotlib\_\_matplotlib-24627 (matplotlib/matplotlib)

cla(), clf() should unset the `.axes` and `.figure` attributes of deparented artists
mpl2.0b3: Removing an artist from its axes unsets its `.axes` attribute, but clearing the axes does not do so.

```
In [11]: f, a = plt.subplots(); l, = a.plot([1, 2]); l.remove(); print(l.axes)
None

In [12]: f, a = plt.subplots(); l, = a.plot([1, 2]); a.cla(); print(l.axes)
Axes(0.125,0.11;0.775x0.77)
```

---

## scikit-learn\_\_scikit-learn-13779 (scikit-learn/scikit-learn)

Voting estimator will fail at fit if weights are passed and an estimator is None
Because we don't check for an estimator to be `None` in `sample_weight` support, `fit` is failing`.

```python
    X, y = load_iris(return_X_y=True)
    voter = VotingClassifier(
        estimators=[('lr', LogisticRegression()),
                    ('rf', RandomForestClassifier())]
    )
    voter.fit(X, y, sample_weight=np.ones(y.shape))
    voter.set_params(lr=None)
    voter.fit(X, y, sample_weight=np.ones(y.shape))
```

```
AttributeError: 'NoneType' object has no attribute 'fit'
```

---
