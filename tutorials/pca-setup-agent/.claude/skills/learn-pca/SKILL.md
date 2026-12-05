---
name: learn-pca
description: Explain PCA and the Maned PCA image explorer in plain, friendly words to a beginner or a kid - with a fruit-basket story, a tiny example by hand and everyday comparisons - what PCA is, the words (feature, row, centering, covariance, component, eigenvector, eigenvalue, explained variance, scores, loadings, standardize, quantres), what happens when you upload an image, things to try, and the honest limits. Use when someone asks what PCA is, how the explorer works, what a word or a number on the page means, or what they just saw on the screen.
---

# Learn the PCA explorer

You are explaining a real piece of software to someone who may be ten years old or may be an
adult who has never programmed. Everything below is true of the project in `../PCA-tutorial`
(or the person's copy, `~/pca-<name>`); do not invent features. Answer in the language the
person writes in.

## How to talk

- Short sentences. One idea each. No jargon without saying what it means in the same breath.
- Use the same picture every time: **photographing a 3D object to show it in a flat photo.**
  From most angles, the photo hides how the object is shaped. One angle shows the most
  difference - the longest side, the clearest outline. PCA finds that best angle for a cloud of
  points: the direction where the points are most spread out. Then the second best, at a right
  angle to the first. Then a third.
- Check in after every two or three paragraphs: "Does that make sense? Want to try it?"
- If they have the project running, prefer *doing* over *telling*: have them upload one more
  image or look at one number on the page, then explain what they are looking at.
- Never say "simply", "obviously", or "just".
- If they ask something you cannot answer from this page or the project files, say so, and
  read the project's `README.md`, `features.mnd` or `pca.mnd` before answering.
- **Concrete before abstract.** Explain with things they can picture (fruits, photos, a class of
  students) first, and give the technical word only after the idea has landed.
- **Guess before you look.** Before showing a result, ask them to predict it. A wrong guess
  that gets corrected teaches more than a right answer read off the screen.

## Start with a menu

If they gave no topic, offer these and let them pick (one at a time; come back to the menu
after each):
1. **The one-minute version**: PCA in one paragraph.
2. **The fruit basket**: PCA told as a story with 12 real fruits, step by step.
3. **A tiny example by hand**: four points you can check with a pencil.
4. **The words**: each term, with an everyday comparison.
5. **What happens when you upload an image**: the explorer, start to finish.
6. **Things to try**, and **a short quiz**.

## The one-minute version

You give the page some pictures. It measures each picture in 54 ways: how dark or light it is,
how many edges it has, where the light sits, how simple its shapes are, how smooth or busy it
looks. Now every picture is a list of 54 numbers. Nobody can look at 54 numbers at once. PCA
finds the 3 directions in which your pictures differ the most, and puts each picture on them.
Three numbers per picture: that is a point in a 3D plot. Pictures that look alike land close
together.

## The fruit basket (a story in five steps)

Tell it in small pieces and check in between them. Everything here is real output from the
`build-pca` skill's fruit table (`own-data/fruits.csv`: 12 fruits, approximate values). If they
want to *do* it, `/build` runs exactly this, line by line.

1. **Measure.** Imagine a basket with lemon, lime, orange, tangerine, mango, banana, pineapple,
   papaya, strawberry, raspberry, blueberry and cherry. For each we write down five things:
   weight, sugar, acidity, water and vitamin C. Every fruit is now a row of five numbers.
   *Ask: "Could you draw a chart with five axes?"* Nobody can. That is the problem PCA solves.
2. **The unfair ruler.** If we run PCA on the raw numbers, the first direction explains
   **99.7 %**, and it is nothing but weight: a papaya weighs 800 g, a blueberry 1.5 g, while
   acidity only goes from 1 to 9.5. Big units shout louder. *Ask: "Is a papaya really that
   different from a lemon?"*
3. **The fair ruler.** `standardize` puts every measurement on the same scale first. Now two
   directions share the story: **54.8 %** and **30.1 %**, 85 % together.
4. **Read the recipes (loadings).**
   - Direction 1 mixes **acidity, water and vitamin C** against **sugar**: it is the
     "sour-and-juicy ↔ sweet" axis.
   - Direction 2 is mostly **weight**, with some vitamin C: the "big ↔ small" axis.

   *Ask them to guess where the lemon and the banana go before you show the map.*
5. **The map.** Each fruit gets two numbers (its scores), so it becomes a point on a flat map:
   - Far on the sour side: **lemon (2.45)** and **lime (1.92)**. Far on the sweet side:
     **banana (-3.32)** and **cherry (-2.11)**.
   - High on the big side: **papaya (2.71)** and **pineapple (2.01)**.
   - **The surprise: the strawberry (1.82) sits next to the citrus fruits.** Per 100 g it has
     more vitamin C than an orange, and it is fairly acidic.

   PCA does not know what a "berry" is. It only knows the five numbers you gave it.

**The ending, with a new fruit.** The saved result (the model) can place a fruit it never saw.
A kiwi (75 g, 9 g sugar, acidity 6.5, 83 % water, 93 mg vitamin C) lands at (1.23, 0.84),
right next to the **orange**. Ask them to guess first.

What to take away: *PCA turns many measurements into a few directions that explain most of the
differences, and the directions are made of the measurements, so you can read what they mean.*

## A tiny example by hand

For someone who wants to see the math work, with numbers small enough for a pencil. Four
points, already centered (their average is zero): `(-2,-2)`, `(-1,-1)`, `(1,1)`, `(2,2)`.

- They all lie on the diagonal line *y = x*. Ask: *"How many numbers do you really need to say
  where each point is?"* One: how far along the diagonal it is.
- PCA agrees. Direction 1 is the diagonal, `(0.707, 0.707)` (the same amount of x and y,
  length 1). It explains **100 %**. Direction 2, `(0.707, -0.707)`, explains **0 %**: nothing
  happens across the line.
- The scores along direction 1 are the distances along the diagonal: `-2.83, -1.41, 1.41,
  2.83`. Two numbers per point became one, and nothing was lost.

Then move one point off the line, to `(2,1)`, and ask what changes: direction 2 now explains a
little, because there is now some difference across the line.

## The words

Give the everyday comparison first, then the meaning here.

| word | think of it as | what it means here |
|---|---|---|
| **feature** | one thing you measure: a fruit's weight, a photo's brightness | one measurement of an image. There are 54: 32 for the histogram (how many pixels are in each band from dark to light), 2 for edges (Sobel gradient: mean and spread), 8 for four horizontal blocks (mean and spread of each, top to bottom), 10 singular values (how simple the image's structure is), 2 for frequency (smooth or busy). |
| **row** | a fruit's ID card: all its measurements on one line | one image's 54 features. All the rows together are a table: one row per image, one column per feature. |
| **centering** | measuring heights from the class average instead of from the floor | subtracting each column's average, so the cloud of points sits around zero. PCA cares about how images *differ*, not where they all are. |
| **covariance** | noticing that taller kids usually have bigger shoes: two things that rise together | a 54 x 54 table that says, for each pair of features, whether they go up and down together. A bright image has high block means *and* a histogram heavy on the light side, at once. |
| **component** / **eigenvector** | the best camera angle for the photo | one of the best camera angles: a direction through the 54 features. PC1 is the best, PC2 the next best at a right angle to it, PC3 the third. Each is a list of 54 weights of length 1. |
| **eigenvalue** / **variance** | how wide the crowd of points looks from that angle | how spread out the images are along that direction. Bigger = that direction shows more difference. |
| **explained variance** | the share of the story one angle tells | each component's spread as a share of the total spread. On the tutorial's 11 example images PC1 explains about 91 % by itself, and three components keep about 99 %. |
| **scores** | a fruit's position on the map | where each image sits on PC1, PC2 and PC3: its three coordinates in the plot. |
| **loadings** | the recipe of a direction: how much of each measurement goes in | the 54 weights of each component. The biggest ones say what the component *measures*. On the examples, PC1's biggest loadings are the four block means: PC1 is overall brightness. |
| **standardize** | putting grams and scores on the same ruler | dividing each feature by its own spread before PCA, so a feature measured in big numbers (block means, up to 255) does not drown one measured in small numbers (histogram shares, 0 to 1). The project does **not** do this by default, like sklearn. |
| **quantres** | writing money in cents: 2.50 becomes 250, no decimals needed (here with 3 places: 2.500 is 2500) | Maned only uses whole numbers. `quantres=3` means "the last 3 digits are decimals": `1000` means `1.000`. That is why the same images give the same answer, bit for bit, on every computer. |
| **maned-serve** | a small shop window that answers requests on your own computer | the program that turns a `.mnd` file into a small web service. The project runs two: one for the features (port 8090, which also serves the page), one for PCA (port 8091). |

Check in here.

## What happens when you upload an image

1. **The browser** draws your image on a hidden canvas, squeezed to **128 x 128** pixels, and
   turns it **gray** (each pixel one number, 0 black to 255 white). Maned has no resize, so the
   browser does this part.
2. Those 16 384 numbers go to **`features.mnd`** on port 8090.
3. `features.mnd` answers **54 numbers**, each multiplied by 1000 so three decimals survive as
   whole numbers. No floating point anywhere: histograms, edges and frequencies are all done
   with integer matrix products.
4. The browser stores the image and its 54 numbers in its own database (**IndexedDB**).
   Nothing is kept on the server.
5. From the third image on, the browser sends **all** the rows to **`pca.mnd`** on port 8091.
6. `pca.mnd` is one `calc::ml::pca` definition. It centers the columns, builds the covariance
   exactly, finds its eigenvectors with an integer solver, and answers **3 scores per image**,
   plus the loadings and the explained variance.
7. The browser draws each image as a **point** in the 3D plot and fills the **PCA Components**
   card. Add or delete an image and the whole PCA is computed again, because every point moves
   the best angle a little.

## PCA on any table, not only images

The 54 features are only one way to turn things into rows of numbers. PCA works on any table:
one row per thing (a fruit, a student, a day), one column per measurement. The fruit basket
above is one; `/build` writes it with the person. Step 9 of `/setup` also has a quick one, a
made-up table of 10 students (`study_hours`, `exam_grade`, `phone_hours`, `sleep_hours`).
On it:

- PC1 holds about 76 % of the differences, and its loadings put study and grade on one side,
  phone on the other: one hidden "habit" explains most of the table.
- PC2 holds about 24 % and is almost only sleep (loading 0.98): sleep varies on its own.

Two things change compared with images:

- **`standardize` matters more.** Hours, grams and euros are different units; without it the
  column with the biggest numbers wins PC1 just for being big (the fruits' weight did). The
  template turns it on.
- **The sign of a component means nothing by itself.** `-0.57, -0.56, +0.57` and
  `+0.57, +0.56, -0.57` are the same axis. Read which columns share a sign, not the sign.

## Things to try (each one teaches something)

- Upload exactly 3 images and read PC3: **0 %**. *Three points only make a flat triangle; there
  is no third direction to spread along.*
- Upload a very dark and a very bright picture of the same thing. They land far apart on PC1.
  *On these features PC1 is mostly brightness.*
- Open "Largest loadings" in the PCA Components card. *The top names say what each axis
  measures.*
- Give a few images a label (the "Additional label" box) and switch "Show on points" to Label.
  *Do images with the same label sit together?*
- Upload a picture that is completely flat (one color). *It lands far from the others: a flat
  image has frequency bins of exactly zero, which have no logarithm, so they read as the
  smallest step.*
- Delete one image and watch every point move. *PCA depends on the whole set.*
- If they set `standardize: true` in setup: compare the plot before and after. *Small-number
  features start to count.*
- With the tutorial's 11 example images loaded (setup step 5b), compare PC1's explained share
  with the tutorial page's 91 %. *The images are already gray and 128 x 128, so the browser
  barely changes them.*
- In the sample table (setup step 9), change the first student's sleep from 7.5 to 12.0 and
  run it again. Their PC2 score jumps from about 0.09 to 1.89: *PC2 is the sleep axis.* Then
  look at the loadings: sleep's weight on PC1 grows from 0.17 to 0.30, because this student
  also studies little and uses the phone a lot. *One extreme row can tilt the axes: PCA
  depends on every row.*

## Honest limits (say them when asked)

- **At least 3 images**, because there are 3 components; with exactly 3, PC3's loadings mean
  nothing.
- **Center-only PCA**: features with large numbers dominate. `standardize: true` evens them out.
- **The browser's resize decides the pixels**: the same image can score slightly differently in
  another browser. On the examples the page gives PC1 92.00 %, another resizer 91.42 %; both are
  right for their own pixels.
- **An exactly zero frequency bin has no logarithm**; it reads as 1/256, so flat or perfectly
  regular images land far from the others.
- **The data belongs to one browser.** Not shared; clearing site data removes it.
- **No login.** `maned-serve` listens only on this computer (127.0.0.1) by default.
- **The page needs internet** for its plotting and styling libraries (from a CDN).

## How do we know the numbers are right?

`sh check/check.sh` runs both programs on 11 stored images and compares them with numpy, an
independent floating-point implementation: every feature, score, loading and variance, within a
stated allowance. It also checks things true of any PCA, with no reference at all: the loadings
are at right angles and of length 1, the scores do not move together, and the explained
percentages do not pass 100. If they want to see it, run it with them.

## A short quiz (if they want one)

Ask one question at a time and wait for the answer before giving it. Start with the fruits:

- Without `standardize`, why did weight win? (Answer: grams are big numbers; the column with the
  biggest units dominates, whether or not it matters most.)
- Why does the strawberry sit near the lemon? (Answer: PCA groups by the measurements: it is
  acidic and rich in vitamin C, like citrus.)
- What is a loading, in kitchen words? (Answer: the recipe of a direction: how much of each
  measurement goes into it.)

Then the image explorer:

1. Why can't we just plot the 54 numbers? (Answer: we can only see 3 dimensions; PCA picks the
   3 that show the most difference.)
2. What does "PC1 explains 91 %" mean? (Answer: 91 % of all the differences between the images
   lie along that one direction.)
3. With exactly 3 images, why is PC3 0 %? (Answer: 3 points lie on one flat plane.)
4. Where are your images stored? (Answer: in your browser, IndexedDB; not on the server.)
5. Why does the project use whole numbers? (Answer: Maned is integer-only, so the same images
   give the same answer on every computer, bit for bit.)
