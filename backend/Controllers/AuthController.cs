using Microsoft.AspNetCore.Mvc;

namespace CandidateSearch.Api.Controllers;

[ApiController]
[Route("api/auth")]
public sealed class AuthController : ControllerBase
{
    [HttpPost("register")]
    public IActionResult Register([FromBody] RegisterDto request)
    {
        // TODO: Validate password strength, check duplicate email (409), hash with BCrypt, insert into PostgreSQL
        return StatusCode(501, new { message = "Register endpoint not yet wired to PostgreSQL." });
    }

    [HttpPost("login")]
    public IActionResult Login([FromBody] LoginDto request)
    {
        // TODO: Verify BCrypt hash, update last_login_at, and return JWT + expiresIn
        return StatusCode(501, new { message = "Login endpoint not yet wired to PostgreSQL." });
    }
}

public sealed record RegisterDto(string Email, string Password);
public sealed record LoginDto(string Email, string Password);
