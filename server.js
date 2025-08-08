const express = require('express');
const session = require('express-session');
const path = require('path');
const bodyParser = require('body-parser');

const app = express();
const PORT = 3000;
const PASSKEY = '1'; // 🔐 Đổi passkey tại đây

// Middleware
app.use(bodyParser.urlencoded({ extended: true }));
app.use(session({
  secret: 'secret-key-farmbot',
  resave: false,
  saveUninitialized: true
}));

// Bảo vệ route dashboard
app.use('/public', (req, res, next) => {
  if (req.session.loggedIn) {
    next();
  } else {
    res.redirect('/login');
  }
});

// Route login
app.get('/', (req, res) => {
  res.redirect('/login');
});

app.get('/login', (req, res) => {
  res.sendFile(path.join(__dirname, 'login.html'));
});

app.post('/login', (req, res) => {
  const { passkey } = req.body;
  if (passkey === '1') {
    req.session.loggedIn = true;
    res.redirect('./public/index.html');
  } else {
    res.send('<h1>Error</h1> <a href="/login">Back</a>');
  }
});

// Route logout
app.get('/logout', (req, res) => {
  req.session.destroy(() => {
    res.redirect('/login');
  });
});

// Serve public files
app.use('/public', express.static(path.join(__dirname, 'public')));

app.listen(PORT, () => {
  console.log(`🚀 Server đang chạy: http://localhost:${PORT}`);
});
