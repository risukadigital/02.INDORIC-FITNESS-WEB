// =====================================
// INDORIC FITNESS - JAVASCRIPT
// =====================================

// =====================================
// 1. MEMBERSHIP REGISTRATION
// =====================================

const formRegistration = document.getElementById("membershipRegistrationForm");

if (formRegistration) {
  formRegistration.addEventListener("submit", async function (event) {
    event.preventDefault();

    const nama = document.getElementById("fullName").value.trim();
    const alamat = document.getElementById("address").value.trim();
    const nomorHP = document.getElementById("phoneNumber").value.trim();
    const email = document.getElementById("emailAddress").value.trim();
    const paket = document.getElementById("membershipPlan").value;
    const pesan = document.getElementById("registrationMessage").value.trim();

    if (!nama || !alamat || !nomorHP || !email || !paket) {
      alert("Please complete all required fields.");
      return;
    }

    try {
      const response = await fetch("/api/membership-registration", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          nama,
          alamat,
          nomorHP,
          email,
          paket,
          pesan,
        }),
      });

      const hasil = await response.json();

      if (!response.ok) {
        alert(hasil.pesan || "Registration failed.");
        return;
      }

      alert(
        hasil.pesan +
          "\n\nMembership Code: " +
          hasil.kode +
          "\nStatus: " +
          hasil.status +
          "\n\nPlease save your membership code.",
      );

      formRegistration.reset();
    } catch (error) {
      alert("Unable to connect to the server. Please try again later.");
    }
  });
}

// =====================================
// 2. MEMBERSHIP VERIFICATION
// =====================================

const formVerification = document.getElementById("membershipVerificationForm");

if (formVerification) {
  formVerification.addEventListener("submit", async function (event) {
    event.preventDefault();

    const nama = document.getElementById("memberName").value.trim();
    const kode = document.getElementById("memberCode").value.trim();

    if (!nama || !kode) {
      alert("Please enter your member name and membership code.");
      return;
    }

    try {
      const response = await fetch("/api/membership-verification", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          nama,
          kode,
        }),
      });

      const hasil = await response.json();

      if (!response.ok) {
        alert(hasil.pesan || "Membership verification failed.");
        return;
      }

      alert(
        "MEMBERSHIP VERIFICATION" +
          "\n\nName: " +
          hasil.nama +
          "\nMembership Code: " +
          hasil.kode +
          "\nMembership Plan: " +
          hasil.paket +
          "\nStatus: " +
          hasil.status +
          "\n\n" +
          hasil.pesan,
      );
    } catch (error) {
      alert("Unable to connect to the server. Please try again later.");
    }
  });
}

// =====================================
// 3. LIGHT MODE
// =====================================

const tombolTema = document.getElementById("tombolTema");

if (tombolTema) {
  tombolTema.addEventListener("click", function () {
    document.body.classList.toggle("tema-terang");
  });
}
